Imports System
Imports System.Collections.Generic

Public Module TestsVb
    Public Function Main() As Integer
        Dim counts As New Dictionary(Of String, Integer) From {
            {"AutoApproved", 8}, {"PendingReview", 4}, {"Declined", 2}
        }
        Dim summary As String = Nothing
        Dim htmlOut As String = Nothing
        Snippets.BuildDailySummary("2026-11-25", counts, 3155000D, 41.5D, summary, htmlOut)
        Dim failures As Integer = 0
        If Not summary.Contains("Applications processed: 14") Then failures += 1 : Console.WriteLine("  FAIL total")
        If Not summary.Contains("AutoApproved") OrElse Not summary.Contains("57.1%") Then failures += 1 : Console.WriteLine("  FAIL percentages")
        If Not htmlOut.Contains("<td>PendingReview</td><td>4</td>") Then failures += 1 : Console.WriteLine("  FAIL html")
        If Not summary.Contains("41.5") Then failures += 1 : Console.WriteLine("  FAIL average risk")
        Console.WriteLine(summary)
        Console.WriteLine("VB snippets: " & If(failures = 0, "all passed", failures.ToString() & " failed"))
        Return If(failures = 0, 0, 1)
    End Function
End Module
