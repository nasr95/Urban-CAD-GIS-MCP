using System;
using System.Drawing;
using System.Text.Json.Nodes;
using Autodesk.AutoCAD.ApplicationServices.Core;
using Autodesk.AutoCAD.Windows;

namespace Civil3DMcp.Activity
{
    /// <summary>The dockable panel in Civil 3D. It opens by itself at the first activity of the session; once the user
    /// closes it, it stays closed until MCPPANEL. CIVIL3D_MCP_PANEL=0 keeps it from opening by itself.</summary>
    internal static class ActivityPanel
    {
        static PaletteSet palette;
        static ActivityView view;
        static bool opened;

        public static void Init()
        {
            opened = Environment.GetEnvironmentVariable("CIVIL3D_MCP_PANEL") == "0";
            Application.Idle += (_, _) => { if (!opened && ActivityLog.Revision > 0) Show(); };
        }

        /// <summary>Main thread only.</summary>
        public static void Show()
        {
            opened = true;
            try
            {
                if (palette == null)
                {
                    bool dark = true;
                    try { dark = Convert.ToInt32(Application.GetSystemVariable("COLORTHEME")) == 0; } catch { }
                    view = new ActivityView(dark, OpenLog);
                    palette = new PaletteSet("Urban CAD-GIS: activity", "MCPPANEL", new Guid("4C1B7E0D-52B7-4D0B-9A57-0E6E5B0C9F31"))
                    {
                        Style = PaletteSetStyles.ShowCloseButton | PaletteSetStyles.ShowAutoHideButton | PaletteSetStyles.ShowPropertiesMenu,
                        DockEnabled = DockSides.Left | DockSides.Right, MinimumSize = new Size(240, 220), Size = new Size(320, 460)
                    };
                    palette.Add("Activity", view);
                }
                palette.Visible = true;
            }
            catch (Exception ex) { PluginEntry.Say($"\n[Civil3D MCP] The activity panel did not open: {ex.Message}\n"); }
        }

        /// <summary>The record of every change, refusal and permission, with the assistant that asked for it.</summary>
        static void OpenLog()
        {
            if (System.IO.File.Exists(Audit.LogFile)) System.Diagnostics.Process.Start("notepad.exe", $"\"{Audit.LogFile}\"");
            else PluginEntry.Say("\n[Civil3D MCP] No change has been made yet, so there is no log.\n");
        }

        /// <summary>A tool is about to hold the main thread: draw first, or the panel would show the step before it.</summary>
        public static void BeforeWork()
        {
            try { if (palette?.Visible == true) view.Redraw(now: true); } catch { }
        }

        /// <summary>One "system.activity" notice from the server, on a listener thread.</summary>
        public static void Notice(object source, JsonObject args, string client)
        {
            int Int(string key) { try { return Math.Clamp(args[key]?.GetValue<int>() ?? 0, 0, 100000); } catch { return 0; } }
            string Text(string key, int max) { var s = args[key]?.ToString() ?? ""; return s.Length <= max ? s : s.Substring(0, max) + "..."; }
            ActivityLog.Apply(source, Text("id", 80), Text("tool", 80), Text("state", 20), client, Int("step"), Int("steps"), Text("error", 200), DateTime.UtcNow);
        }
    }
}
