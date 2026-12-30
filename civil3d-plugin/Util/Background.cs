using System;
using System.Threading;

namespace Civil3DMcp
{
    /// <summary>
    /// Work on a thread of its own. An exception that leaves such a thread ends the whole process, so inside Civil 3D
    /// one dropped connection took the application and the user's unsaved work with it.
    /// </summary>
    internal static class Background
    {
        internal static Thread Start(Action work)
        {
            var thread = new Thread(() =>
            {
                try { work(); }
                catch (Exception) { }       // the connection broke; there is nobody left to tell
            }) { IsBackground = true };
            thread.Start();
            return thread;
        }
    }
}
