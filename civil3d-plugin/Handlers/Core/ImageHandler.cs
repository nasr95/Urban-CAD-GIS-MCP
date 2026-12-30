using System;
using System.IO;
using System.Reflection;
using System.Runtime.InteropServices;
using Autodesk.AutoCAD.ApplicationServices;

namespace Civil3DMcp.Handlers
{
    /// <summary>
    /// doc.image: a PNG of what the active drawing window shows right now, so Claude can look at its work.
    /// Uses AutoCAD's own preview of the drawing's current view (not a screen capture, so other windows on top
    /// don't matter). A graphics-system snapshot of the viewport came out all black in Civil 3D 2027.
    /// System.Drawing is used through reflection because the plugin doesn't reference it; it is always loaded in
    /// Civil 3D.
    /// </summary>
    public static class ImageHandler
    {
        [StructLayout(LayoutKind.Sequential)] struct RECT { public int Left, Top, Right, Bottom; }
        [DllImport("user32.dll")] static extern bool GetClientRect(IntPtr hWnd, out RECT r);

        [Tool("doc.image", ReadOnly = true)]
        public static object Image(Args a, Ctx c)
        {
            int maxWidth = Math.Max(200, Math.Min(a.Int("width", 1024), 2000));
            if (!GetClientRect(c.Doc.Window.Handle, out var rc) || rc.Right - rc.Left < 10 || rc.Bottom - rc.Top < 10)
                throw new InvalidOperationException("The drawing window is too small or minimised to take a picture.");
            int w = rc.Right - rc.Left, h = rc.Bottom - rc.Top;
            int outW = Math.Min(w, maxWidth), outH = (int)Math.Round(h * (double)outW / w);
            var snapshot = typeof(DocumentExtension).GetMethod("CapturePreviewImage")
                .Invoke(null, new object[] { c.Doc, (uint)outW, (uint)outH });
            if (snapshot == null) throw new InvalidOperationException("Civil 3D returned no picture.");
            var drawing = snapshot.GetType().Assembly;                          // System.Drawing.Common
            try
            {
                var formatType = drawing.GetType("System.Drawing.Imaging.ImageFormat");
                var png = formatType.GetProperty("Png", BindingFlags.Public | BindingFlags.Static).GetValue(null);
                using var ms = new MemoryStream();
                snapshot.GetType().GetMethod("Save", new[] { typeof(Stream), formatType }).Invoke(snapshot, new[] { ms, png });
                return new
                {
                    png_base64 = Convert.ToBase64String(ms.ToArray()),
                    width = (int)snapshot.GetType().GetProperty("Width").GetValue(snapshot),
                    height = (int)snapshot.GetType().GetProperty("Height").GetValue(snapshot),
                    drawing = DocIds.Name(c.Doc),
                    view = Convert.ToInt32(Application.GetSystemVariable("TILEMODE")) == 1 ? "model space" : "layout",
                    note = "This is the current view. Call doc_zoom_extents first to see the whole drawing."
                };
            }
            finally { (snapshot as IDisposable)?.Dispose(); }
        }
    }
}
