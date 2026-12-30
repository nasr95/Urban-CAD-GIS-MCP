using System;
using System.Collections.Generic;
using System.Linq;
using System.Windows;
using ArcGIS.Desktop.Core;
using ArcGIS.Desktop.Framework;
using ArcGIS.Desktop.Framework.Contracts;

namespace UrbanCadArcGIS
{
    /// <summary>Starts with ArcGIS Pro and listens for the MCP server.</summary>
    internal class LinkModule : Module
    {
        internal static Listener Listener;

        protected override bool Initialize()
        {
            Listener = Listener.StartFirstFree();
            return base.Initialize();
        }

        protected override void Uninitialize()
        {
            Listener?.Stop();
            base.Uninitialize();
        }
    }

    internal class StatusButton : Button
    {
        protected override void OnClick()
        {
            var link = LinkModule.Listener;
            var state = link == null ? "The link is off: every port it uses is taken." : $"The link is on, on this computer only (port {link.Port}).";
            var allowed = Permission.Allowed();
            if (allowed.Count == 0)
            {
                MessageBox.Show(state + "\n\nNo assistant may change a project yet. ArcGIS Pro asks you before the first change.", Permission.Caption);
                return;
            }
            var text = $"{state}\n\nAllowed to change a project:\n{string.Join("\n", allowed)}\n\nTake these permissions back?";
            if (MessageBox.Show(text, Permission.Caption, MessageBoxButton.YesNo, MessageBoxImage.Question, MessageBoxResult.No) == MessageBoxResult.Yes)
                Permission.Revoke();
        }
    }

    /// <summary>Asks the user once per project and assistant before its first change. Reading, pictures and files the
    /// user asked for never ask. A No holds for 30 seconds, so a retry can't nag. On the UI thread only.</summary>
    internal static class Permission
    {
        internal const string Caption = "Urban CAD-GIS link";

        /// <summary>What changes nothing in the project or its data. Everything else asks: a new command is a change
        /// until it is written here.</summary>
        static readonly HashSet<string> Reads = new() { "status", "layers", "query", "picture", "zoom", "edit_preview", "layout_export", "export_data" };
        static readonly Dictionary<(string project, string client), string> Granted = new();
        static readonly Dictionary<(string project, string client), DateTime> DeniedUntil = new();

        public static List<string> Allowed() => Granted.Values.ToList();
        public static void Revoke() => Granted.Clear();

        /// <summary>Null when the command may run, otherwise the refusal.</summary>
        public static string Check(string command, string client)
        {
            if (Reads.Contains(command)) return null;
            var project = Project.Current;
            var key = (project.URI, client);
            if (Granted.ContainsKey(key)) return null;
            if (!(DeniedUntil.TryGetValue(key, out var until) && DateTime.UtcNow < until))
            {
                var answer = MessageBox.Show(FrameworkApplication.Current.MainWindow,
                    $"{client} wants to change the project '{project.Name}' (first change: {command.Replace('_', ' ')}).\n\n"
                    + $"Allow {client} to change this project until you close ArcGIS Pro?\n\n"
                    + "Reading never asks. The button 'Assistant link' on the Add-In tab takes the permission back.",
                    Caption, MessageBoxButton.YesNo, MessageBoxImage.Question, MessageBoxResult.No);
                if (answer == MessageBoxResult.Yes) { Granted[key] = $"{client}: {project.Name}"; return null; }
                DeniedUntil[key] = DateTime.UtcNow.AddSeconds(30);
            }
            return $"The user said No in ArcGIS Pro to changes in '{project.Name}'. Nothing was changed. Ask the user whether to go ahead.";
        }
    }
}
