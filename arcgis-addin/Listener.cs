using System;
using System.IO;
using System.Linq;
using System.Net;
using System.Net.Sockets;
using System.Reflection;
using System.Security.Cryptography;
using System.Text;
using System.Text.Json.Nodes;
using System.Threading;
using System.Threading.Tasks;
using ArcGIS.Desktop.Core;
using ArcGIS.Desktop.Core.Geoprocessing;
using ArcGIS.Desktop.Framework;

namespace UrbanCadArcGIS
{
    /// <summary>
    /// One JSON request per line, one JSON answer per line, on 127.0.0.1 only:
    /// {"id":1,"token":"...","command":"layers","args":{...},"client":"Codex"} -> {"id":1,"ok":true,"result":{...}}.
    /// The token is new at every start, in %LOCALAPPDATA%\UrbanCad\arcgis-&lt;port&gt;, which only this Windows user can
    /// read: a web page can reach the port and not the file. The commands themselves are Python (Install/urban_cad.py),
    /// run by ArcGIS Pro as a geoprocessing tool, so they are the same code on every release from 3.3.
    /// </summary>
    internal sealed class Listener
    {
        const int BasePort = 8785, PortCount = 10;
        internal int Port { get; private set; }
        readonly string token = Convert.ToHexString(RandomNumberGenerator.GetBytes(32));
        readonly SemaphoreSlim oneAtATime = new(1, 1);
        TcpListener tcp;
        volatile bool running;

        string TokenFile => Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData), "UrbanCad", $"arcgis-{Port}");

        internal static Listener StartFirstFree()
        {
            for (int port = BasePort; port < BasePort + PortCount; port++)
            {
                var link = new Listener { Port = port, tcp = new TcpListener(IPAddress.Loopback, port) };
                try { link.tcp.Start(); }
                catch (SocketException) { continue; }      // another ArcGIS Pro has it
                Directory.CreateDirectory(Path.GetDirectoryName(link.TokenFile));
                File.WriteAllText(link.TokenFile, link.token, Encoding.ASCII);
                link.running = true;
                new Thread(link.Accept) { IsBackground = true, Name = "UrbanCad link" }.Start();
                return link;
            }
            return null;
        }

        internal void Stop()
        {
            running = false;
            try { tcp.Stop(); File.Delete(TokenFile); } catch { }
        }

        void Accept()
        {
            while (running)
            {
                try
                {
                    var wire = tcp.AcceptTcpClient();
                    new Thread(() => { try { Serve(wire); } catch (IOException) { } }) { IsBackground = true }.Start();
                }
                catch { if (!running) return; }
            }
        }

        void Serve(TcpClient wire)
        {
            using (wire)
            using (var stream = wire.GetStream())
            using (var reader = new StreamReader(stream, new UTF8Encoding(false)))
            using (var writer = new StreamWriter(stream, new UTF8Encoding(false)) { AutoFlush = true })
            {
                string line;
                while (running && (line = reader.ReadLine()) != null)
                {
                    JsonObject request = null;
                    try { request = JsonNode.Parse(line) as JsonObject; } catch { }
                    if (request == null || !TokenMatches(request["token"]?.ToString()))
                    {
                        // A browser's HTTP request, or a stranger: answered once, and nothing more is read.
                        writer.WriteLine(Refusal("Missing or wrong token.").ToJsonString());
                        return;
                    }
                    JsonObject answer;
                    try { answer = Run(request).GetAwaiter().GetResult(); }
                    catch (Exception ex) { answer = Refusal($"{ex.GetType().Name}: {ex.Message}"); }
                    answer["id"] = request["id"]?.DeepClone();
                    writer.WriteLine(answer.ToJsonString());
                }
            }
        }

        bool TokenMatches(string given) => given != null
            && CryptographicOperations.FixedTimeEquals(Encoding.UTF8.GetBytes(given), Encoding.UTF8.GetBytes(token));

        static JsonObject Refusal(string error, string kind = "failed") => new() { ["ok"] = false, ["kind"] = kind, ["error"] = error };

        /// <summary>The name the client gives itself is only a label: one short line of plain characters, or it could
        /// write its own text into the question.</summary>
        static string ClientName(string given)
        {
            var plain = new string((given ?? "").Where(c => char.IsLetterOrDigit(c) || " .-_".Contains(c)).Take(30).ToArray()).Trim();
            return plain.Any(char.IsLetterOrDigit) ? plain : "An AI assistant";
        }

        async Task<JsonObject> Run(JsonObject request)
        {
            var command = request["command"]?.ToString() ?? "";
            var ui = FrameworkApplication.Current.Dispatcher;
            await oneAtATime.WaitAsync();
            try
            {
                var refusal = await ui.InvokeAsync(() => Project.Current == null
                    ? "No project is open in ArcGIS Pro. Ask the user to open or create one."
                    : Permission.Check(command, ClientName(request["client"]?.ToString())));
                if (refusal != null) return Refusal(refusal, "refused");
                return await Python(command, request["args"] as JsonObject ?? new JsonObject());
            }
            finally { oneAtATime.Release(); }
        }

        static async Task<JsonObject> Python(string command, JsonObject args)
        {
            var folder = Path.Combine(Path.GetTempPath(), "UrbanCad-" + Guid.NewGuid().ToString("N"));
            Directory.CreateDirectory(folder);
            try
            {
                string ask = Path.Combine(folder, "ask.json"), answer = Path.Combine(folder, "answer.json");
                File.WriteAllText(ask, new JsonObject { ["command"] = command, ["args"] = args.DeepClone() }.ToJsonString(), new UTF8Encoding(false));
                var here = Path.GetDirectoryName(Assembly.GetExecutingAssembly().Location);
                var tool = Path.Combine(here, "UrbanCad.pyt", "Run");
                // None: it stays out of the history, and its files are not added to the map.
                var done = await await FrameworkApplication.Current.Dispatcher.InvokeAsync(() =>
                    Geoprocessing.ExecuteToolAsync(tool, Geoprocessing.MakeValueArray(ask, answer), null, null, null, GPExecuteToolFlags.None));
                if (File.Exists(answer)) return (JsonObject)JsonNode.Parse(File.ReadAllText(answer, Encoding.UTF8));
                return Refusal("ArcGIS Pro did not run the command: " + string.Join(" ", done.Messages.Select(m => m.Text)));
            }
            finally { try { Directory.Delete(folder, true); } catch { } }
        }
    }
}
