using System;
using System.Collections.Generic;
using System.Linq;

namespace Civil3DMcp.Activity
{
    public enum StepState { Running, Done, Failed, Cancelled }

    /// <summary>One tool call, or one step of a batch, as the panel shows it.</summary>
    public sealed class Step
    {
        public string Id, Tool, Client, Error;
        public int Index, Total;                 // 3 of 12; 0 outside a batch
        public StepState State;
        public DateTime Started, Ended;
        internal object Source;
        public TimeSpan Elapsed(DateTime now) => (State == StepState.Running ? now : Ended) - Started;

        /// <summary>"c3d_surface_create" reads "Surface create".</summary>
        public string Title
        {
            get
            {
                var t = Tool ?? "";
                foreach (var p in new[] { "c3d_", "acad_", "aca_" })
                    if (t.StartsWith(p, StringComparison.Ordinal)) { t = t.Substring(p.Length); break; }
                t = t.Replace('_', ' ').Trim();
                return t.Length == 0 ? "?" : char.ToUpperInvariant(t[0]) + t.Substring(1);
            }
        }
    }

    /// <summary>
    /// What the assistants are doing, from the notices the MCP server sends for every tool call and batch step
    /// ("system.activity"): also for the AutoCAD tools that never pass through this plugin. Keeps the last 100, in
    /// memory only. Used from the listener threads and the main thread. Plain C#, so it is tested without AutoCAD.
    /// The idea of the panel comes from ArcGIS Pro Bridge for Codex (Apache-2.0); no code of it is used.
    /// </summary>
    public static class ActivityLog
    {
        public const int Keep = 100;
        static readonly object Gate = new();
        static readonly List<Step> Steps = new();
        static int done, failed;

        /// <summary>Goes up with every change, so the panel redraws only when there is something new.</summary>
        public static long Revision { get; private set; }

        public static void Apply(object source, string id, string tool, string state, string client, int index, int total, string error, DateTime now)
        {
            if (string.IsNullOrEmpty(id)) return;
            lock (Gate)
            {
                var step = Steps.LastOrDefault(s => s.Id == id);
                if (step == null)
                {
                    step = new Step { Id = id, Tool = tool, Client = client, Index = index, Total = total, Started = now, Source = source };
                    Steps.Add(step);
                    if (Steps.Count > Keep) Steps.RemoveAt(0);
                }
                else if (step.State != StepState.Running) return;      // a late notice never reopens a finished step
                step.State = state switch
                {
                    "done" => StepState.Done, "failed" => StepState.Failed, "cancelled" => StepState.Cancelled, _ => StepState.Running
                };
                Close(step, error, now);
                Revision++;
            }
        }

        static void Close(Step step, string error, DateTime now)
        {
            if (step.State == StepState.Running) return;
            step.Ended = now;
            step.Error = error;
            if (step.State == StepState.Done) done++; else if (step.State == StepState.Failed) failed++;
        }

        /// <summary>The server went away: nothing it started can still be reported.</summary>
        public static void Disconnected(object source, DateTime now)
        {
            lock (Gate)
                foreach (var s in Steps.Where(s => s.Source == source && s.State == StepState.Running).ToList())
                {
                    s.State = StepState.Cancelled;
                    Close(s, "The assistant disconnected", now);
                    Revision++;
                }
        }

        /// <summary>The steps, newest first, with how many are done and failed since the panel was cleared.</summary>
        public static (List<Step> steps, int done, int failed) Read()
        {
            lock (Gate) return (Enumerable.Reverse(Steps).ToList(), done, failed);
        }

        /// <summary>Forgets what is finished. What is running stays.</summary>
        public static void Clear()
        {
            lock (Gate) { Steps.RemoveAll(s => s.State != StepState.Running); done = failed = 0; Revision++; }
        }

        public static string Time(TimeSpan t) =>
            t.TotalSeconds < 10 ? $"{Math.Max(0, t.TotalSeconds):0.0} s"
            : t.TotalMinutes < 1 ? $"{t.TotalSeconds:0} s" : $"{(int)t.TotalMinutes}:{t.Seconds:00} min";
    }
}
