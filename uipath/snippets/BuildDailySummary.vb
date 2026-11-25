' @snippet BuildDailySummary
' @where   MapleLoan.Reporter -> Main.xaml -> Invoke Code (Language: VBNet)
' @arg In  in_ReportDate    String
' @arg In  in_StatusCounts  System.Collections.Generic.Dictionary(Of String, Int32)
' @arg In  in_TotalAmount   Decimal
' @arg In  in_AverageRisk   Decimal
' @arg Out out_Summary      String
' @arg Out out_Html         String
' VB.NET on purpose: the project language is C#, but Invoke Code lets you pick
' VBNet per activity. Lots of existing bank automations are still VB.NET.
Dim total As Integer = 0
For Each kv As System.Collections.Generic.KeyValuePair(Of String, Integer) In in_StatusCounts
    total += kv.Value
Next

Dim sb As New System.Text.StringBuilder()
sb.AppendLine("MapleLoan daily summary for " & in_ReportDate)
sb.AppendLine("Applications processed: " & total.ToString())
For Each kv As System.Collections.Generic.KeyValuePair(Of String, Integer) In in_StatusCounts
    Dim pct As Double = If(total = 0, 0, kv.Value * 100.0 / total)
    sb.AppendLine(String.Format("  {0,-14} {1,4}  ({2:0.0}%)", kv.Key, kv.Value, pct))
Next
sb.AppendLine("Total requested: " & in_TotalAmount.ToString("C0", System.Globalization.CultureInfo.GetCultureInfo("en-CA")))
sb.AppendLine("Average risk score: " & in_AverageRisk.ToString("0.0"))
out_Summary = sb.ToString()

Dim rows As New System.Text.StringBuilder()
For Each kv As System.Collections.Generic.KeyValuePair(Of String, Integer) In in_StatusCounts
    rows.Append("<tr><td>" & System.Net.WebUtility.HtmlEncode(kv.Key) & "</td><td>" & kv.Value.ToString() & "</td></tr>")
Next
out_Html = "<h3>MapleLoan daily summary - " & System.Net.WebUtility.HtmlEncode(in_ReportDate) & "</h3>" &
           "<table border=""1"" cellpadding=""4""><tr><th>Status</th><th>Count</th></tr>" & rows.ToString() & "</table>" &
           "<p>Total requested: " & in_TotalAmount.ToString("C0", System.Globalization.CultureInfo.GetCultureInfo("en-CA")) &
           " | Average risk: " & in_AverageRisk.ToString("0.0") & "</p>"
