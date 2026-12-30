using System;
using System.Drawing;
using System.Linq;
using System.Windows.Forms;

namespace Civil3DMcp.Activity
{
    /// <summary>The panel's content: what runs now, the progress of the batch, and the last steps. No AutoCAD types,
    /// so it can be shown and pictured outside it.</summary>
    public sealed class ActivityView : UserControl
    {
        readonly Color back, text, soft, line;
        static readonly Color Blue = Color.FromArgb(64, 148, 255), Green = Color.FromArgb(52, 168, 83), Red = Color.FromArgb(229, 83, 75);
        readonly Label title = new(), sub = new(), totals = new();
        readonly Panel bar = new(), fill = new();
        readonly DataGridView list = new();
        readonly Button clear = new(), log = new();
        readonly System.Windows.Forms.Timer timer = new() { Interval = 300 };
        long shown = -1;

        public ActivityView(bool dark, Action openLog = null)
        {
            back = dark ? Color.FromArgb(46, 52, 64) : Color.White;
            text = dark ? Color.FromArgb(236, 239, 244) : Color.FromArgb(32, 33, 36);
            soft = dark ? Color.FromArgb(160, 168, 180) : Color.FromArgb(95, 99, 104);
            line = dark ? Color.FromArgb(66, 74, 90) : Color.FromArgb(222, 225, 230);
            BackColor = back; ForeColor = text; Font = new Font("Segoe UI", 9f); AutoScaleMode = AutoScaleMode.Dpi;
            MinimumSize = new Size(220, 200);

            var grid = new TableLayoutPanel { Dock = DockStyle.Fill, ColumnCount = 1, RowCount = 5, Padding = new Padding(10, 10, 10, 8) };
            title.Font = new Font("Segoe UI Semibold", 11.5f);
            foreach (var l in new[] { title, sub, totals })
            {
                l.AutoSize = false; l.AutoEllipsis = true; l.Dock = DockStyle.Fill; l.UseMnemonic = false; l.Margin = Padding.Empty;
                l.TextAlign = ContentAlignment.MiddleLeft;
            }
            sub.ForeColor = soft; totals.ForeColor = soft;
            bar.BackColor = line; bar.Dock = DockStyle.Fill; bar.Margin = new Padding(0, 4, 0, 8);
            fill.BackColor = Blue; fill.Dock = DockStyle.Left; fill.Width = 0; bar.Controls.Add(fill);

            list.Dock = DockStyle.Fill; list.Margin = Padding.Empty; list.BackgroundColor = back; list.BorderStyle = BorderStyle.None;
            list.ReadOnly = true; list.AllowUserToAddRows = list.AllowUserToResizeRows = false; list.RowHeadersVisible = list.ColumnHeadersVisible = false;
            list.CellBorderStyle = DataGridViewCellBorderStyle.SingleHorizontal; list.GridColor = line; list.MultiSelect = false;
            list.SelectionMode = DataGridViewSelectionMode.FullRowSelect; list.AutoSizeRowsMode = DataGridViewAutoSizeRowsMode.AllCells;
            list.DefaultCellStyle = new DataGridViewCellStyle
            {
                BackColor = back, ForeColor = text, SelectionBackColor = back, SelectionForeColor = text,
                WrapMode = DataGridViewTriState.True, Padding = new Padding(0, 3, 0, 3), Alignment = DataGridViewContentAlignment.TopLeft
            };
            list.Columns.Add(new DataGridViewTextBoxColumn { AutoSizeMode = DataGridViewAutoSizeColumnMode.None, Width = 26 });
            list.Columns.Add(new DataGridViewTextBoxColumn { AutoSizeMode = DataGridViewAutoSizeColumnMode.Fill });
            list.Columns.Add(new DataGridViewTextBoxColumn { AutoSizeMode = DataGridViewAutoSizeColumnMode.AllCells });
            list.Columns[2].DefaultCellStyle.ForeColor = list.Columns[2].DefaultCellStyle.SelectionForeColor = soft;
            list.Columns[2].DefaultCellStyle.WrapMode = DataGridViewTriState.False;

            clear.Text = "Clear"; log.Text = "Edit log"; log.Visible = openLog != null;
            foreach (var b in new[] { clear, log })
            {
                b.AutoSize = true; b.FlatStyle = FlatStyle.Flat; b.FlatAppearance.BorderColor = line; b.Dock = DockStyle.Right;
            }
            log.Click += (_, _) => openLog();
            clear.Click += (_, _) => { ActivityLog.Clear(); Redraw(); };
            var foot = new Panel { Dock = DockStyle.Fill, Margin = new Padding(0, 6, 0, 0) };
            foot.Controls.Add(totals); foot.Controls.Add(log); foot.Controls.Add(clear);

            foreach (var h in new float[] { 28, 20, 16 }) grid.RowStyles.Add(new RowStyle(SizeType.Absolute, h));
            grid.RowStyles.Add(new RowStyle(SizeType.Percent, 100)); grid.RowStyles.Add(new RowStyle(SizeType.Absolute, 36));
            Control[] rows = { title, sub, bar, list, foot };
            for (int i = 0; i < rows.Length; i++) grid.Controls.Add(rows[i], 0, i);
            Controls.Add(grid);

            timer.Tick += (_, _) => Redraw();
            timer.Start();
            Redraw();
        }

        /// <summary>Shows the present state at once, also when the program is about to be busy with a tool.</summary>
        public void Redraw(bool now = false)
        {
            var (steps, done, failed) = ActivityLog.Read();
            // A batch is running with its steps inside it: the step is what the user wants to read.
            var current = steps.FirstOrDefault(s => s.State == StepState.Running && s.Total > 0) ?? steps.FirstOrDefault(s => s.State == StepState.Running);
            var clock = DateTime.UtcNow;
            title.Text = current?.Title ?? (steps.Count == 0 ? "No activity yet" : "Ready");
            title.ForeColor = current != null ? Blue : text;
            sub.Text = current == null
                ? (steps.Count == 0 ? "Steps appear here while an assistant works." : $"Last: {steps[0].Title}, by {steps[0].Client}")
                : string.Join("  ·  ", new[] { current.Client, current.Total > 0 ? $"step {current.Index} of {current.Total} ({100 * Math.Max(0, current.Index - 1) / current.Total}%)" : null, ActivityLog.Time(current.Elapsed(clock)) }.Where(p => p != null));
            bar.Visible = current?.Total > 0;
            if (bar.Visible) fill.Width = bar.Width * Math.Max(0, current.Index - 1) / current.Total;
            totals.Text = $"{done} done, {failed} failed";
            totals.ForeColor = failed > 0 ? Red : soft;
            if (shown != ActivityLog.Revision)
            {
                shown = ActivityLog.Revision;
                list.Rows.Clear();
                foreach (var s in steps)
                {
                    var name = s.Title + (s.Total > 0 ? $"  ({s.Index}/{s.Total})" : "") + (string.IsNullOrEmpty(s.Error) ? "" : "\n" + s.Error);
                    var row = list.Rows[list.Rows.Add(Mark(s.State), name, s.State == StepState.Running ? "" : ActivityLog.Time(s.Elapsed(clock)))];
                    var color = s.State switch { StepState.Done => Green, StepState.Failed => Red, StepState.Running => Blue, _ => soft };
                    row.Cells[0].Style.ForeColor = row.Cells[0].Style.SelectionForeColor = color;
                    if (s.State == StepState.Failed) row.Cells[1].Style.ForeColor = row.Cells[1].Style.SelectionForeColor = Red;
                }
            }
            if (now) Refresh();
        }

        static string Mark(StepState s) => s switch { StepState.Done => "✔", StepState.Failed => "✖", StepState.Running => "▶", _ => "–" };

        protected override void Dispose(bool disposing) { if (disposing) timer.Dispose(); base.Dispose(disposing); }
    }
}
