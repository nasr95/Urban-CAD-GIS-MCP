using System;

namespace Civil3DMcp
{
    internal static class PictureSize
    {
        /// <summary>The size of doc.image's picture, in the drawing window's shape. A minimised Civil 3D still draws
        /// its view, but its window is then about 150 x 50 pixels, so a window narrower than 800 does not set the
        /// picture's width: the width asked for does.</summary>
        internal static (int Width, int Height) Of(int windowWidth, int windowHeight, int maxWidth)
        {
            int width = windowWidth < 800 ? maxWidth : Math.Min(windowWidth, maxWidth);
            return (width, (int)Math.Round(windowHeight * (double)width / windowWidth));
        }
    }
}
