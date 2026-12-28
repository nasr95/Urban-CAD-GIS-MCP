using System;
using System.Collections.Generic;
using System.Linq;
using System.Runtime.InteropServices;
using Autodesk.AutoCAD.ApplicationServices;

namespace Civil3DMcp
{
    /// <summary>
    /// Asks the user once per open drawing and assistant, in Civil 3D itself, before its first change. Reading never
    /// asks. A Yes lasts until the drawing closes or MCPREVOKE; a No refuses edits for 30 seconds so a retry can't
    /// nag. Set CIVIL3D_MCP_ASK=0 for Civil 3D (not the MCP server) to turn the question off. Main thread only.
    /// </summary>
    internal static class EditPermission
    {
        [DllImport("user32.dll", CharSet = CharSet.Unicode)]
        private static extern int MessageBoxW(IntPtr hWnd, string text, string caption, uint type);
        private const uint MB_YESNO = 0x4, MB_ICONQUESTION = 0x20, MB_DEFBUTTON2 = 0x100, MB_SETFOREGROUND = 0x10000;
        private const int IDYES = 6;
        internal const string Caption = "Civil 3D MCP";

        // Keyed by the drawing id (DocIds), so a closed and reopened drawing asks again, and by the assistant's name:
        // a Yes to one is not a Yes to another. MCPALLOW allows them all (Anyone).
        private const string Anyone = "*";
        private static string Key(string id, string client) => id + "|" + client;
        private static readonly HashSet<string> Granted = new();
        private static readonly Dictionary<string, DateTime> DeniedUntil = new();

        /// <summary>Tools that only change the view or only write a file you name, so they never ask.</summary>
        private static readonly HashSet<string> Harmless = new(StringComparer.OrdinalIgnoreCase) { "doc.zoom_extents", "landxml.export", "lisp.save", "dynamo.save", "stakeout.export" };

        public static bool Enabled =>
            !string.Equals(Environment.GetEnvironmentVariable("CIVIL3D_MCP_ASK"), "0", StringComparison.Ordinal);

        /// <summary>Who may edit this drawing, for MCPSTATUS; null when nobody may yet.</summary>
        public static string GrantedTo(Document d)
        {
            var names = Granted.Where(k => k.StartsWith(Key(DocIds.Of(d), ""), StringComparison.Ordinal))
                               .Select(k => k.Substring(k.IndexOf('|') + 1)).ToList();
            return names.Count == 0 ? null : names.Contains(Anyone) ? "Any assistant" : string.Join(", ", names);
        }

        public static void GrantAnyone(Document d) => Granted.Add(Key(DocIds.Of(d), Anyone));

        public static int RevokeAll()
        {
            int n = Granted.Select(k => k.Substring(0, k.IndexOf('|'))).Distinct().Count();
            Granted.Clear();
            return n;
        }

        /// <summary>Null when the tool may change the drawing; otherwise the refusal message.</summary>
        public static string Check(Document d, string tool, string client)
        {
            if (!Enabled || Harmless.Contains(tool)) return null;
            var id = DocIds.Of(d);
            var key = Key(id, client);
            if (Granted.Contains(key) || Granted.Contains(Key(id, Anyone))) return null;
            if (DeniedUntil.TryGetValue(key, out var until) && DateTime.UtcNow < until)
                return Refusal(d, "a moment ago");
            IntPtr owner = IntPtr.Zero;
            try { owner = Application.MainWindow.Handle; } catch { }
            var answer = MessageBoxW(owner,
                $"{client} wants to change the drawing '{DocIds.Name(d)}' (first change: {tool}).\n\n"
                + $"Allow {(client == Security.ClientName(null) ? "it" : client)} to edit this drawing until you close it?\n\n"
                + "Reading the drawing never asks. Type MCPREVOKE to take the permission back.",
                Caption, MB_YESNO | MB_ICONQUESTION | MB_DEFBUTTON2 | MB_SETFOREGROUND);
            bool yes = answer == IDYES;
            Audit.Permission(d, tool, yes, client);
            if (yes) { Granted.Add(key); DeniedUntil.Remove(key); return null; }
            DeniedUntil[key] = DateTime.UtcNow.AddSeconds(30);
            return Refusal(d, "just now");
        }

        static string Refusal(Document d, string when) =>
            $"Editing not allowed: the user said No in Civil 3D {when} to changes in '{DocIds.Name(d)}'. Nothing was "
            + "changed. Ask the user whether to go ahead; they can allow it by typing MCPALLOW in Civil 3D.";
    }
}
