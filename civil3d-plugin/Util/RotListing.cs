using System;
using System.Runtime.InteropServices;
using System.Runtime.InteropServices.ComTypes;
using Autodesk.AutoCAD.ApplicationServices;

namespace Civil3DMcp
{
    /// <summary>
    /// Lists this Civil 3D in Windows' Running Object Table as "!UrbanCad.AutoCAD:&lt;port&gt;:&lt;pid&gt;".
    /// Windows registers only the first AutoCAD started under its ProgID, so a Civil 3D opened after a plain
    /// AutoCAD could not be reached over COM, and the MCP server's general tools worked in the other one.
    /// The server reads the listing in backends/plugin_instance.py.
    /// </summary>
    internal static class RotListing
    {
        const int KeepsAlive = 1;      // ROTFLAGS_REGISTRATIONKEEPSALIVE
        static int _cookie;

        [DllImport("ole32.dll")]
        static extern int GetRunningObjectTable(int reserved, out IRunningObjectTable table);

        [DllImport("ole32.dll", CharSet = CharSet.Unicode)]
        static extern int CreateItemMoniker(string delimiter, string item, out IMoniker moniker);

        internal static void Publish(int port)
        {
            try
            {
                Remove();
                Marshal.ThrowExceptionForHR(GetRunningObjectTable(0, out var table));
                Marshal.ThrowExceptionForHR(CreateItemMoniker(
                    "!", $"UrbanCad.AutoCAD:{port}:{Environment.ProcessId}", out var moniker));
                _cookie = table.Register(KeepsAlive, Application.AcadApplication, moniker);
            }
            catch (System.Exception ex)
            {
                // The plugin tools still work; only the general tools cannot find this Civil 3D.
                PluginEntry.Say($"\n[Civil3D MCP] Could not list this Civil 3D for COM: {ex.Message}\n");
            }
        }

        internal static void Remove()
        {
            if (_cookie == 0) return;
            try
            {
                Marshal.ThrowExceptionForHR(GetRunningObjectTable(0, out var table));
                table.Revoke(_cookie);
            }
            catch (System.Exception) { }       // the process is closing: Windows drops the entry itself
            _cookie = 0;
        }
    }
}
