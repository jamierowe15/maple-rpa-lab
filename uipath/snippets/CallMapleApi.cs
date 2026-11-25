// @snippet CallMapleApi
// @where   MapleLoan.Common library -> Api\CallMapleApi.xaml -> Invoke Code (Language: CSharp)
// @arg In  in_BaseUrl         String
// @arg In  in_Method          String
// @arg In  in_Path            String
// @arg In  in_JsonBody        String
// @arg In  in_ApiKey          System.Security.SecureString
// @arg In  in_Actor           String
// @arg In  in_TimeoutSeconds  Int32
// @arg Out out_StatusCode     Int32
// @arg Out out_Body           String
// @arg Out out_ElapsedMs      Int32
// One HTTP call to Maple Core Banking. Never throws: network errors and timeouts
// come back as out_StatusCode = 0 so the calling workflow can classify them
// (0 / 5xx = System exception -> retry; 404 / 409 / 422 = Business exception).
// The API key arrives as a SecureString (from an Orchestrator Credential asset)
// and is only turned into plain text inside this call. It is never logged.
var sw = System.Diagnostics.Stopwatch.StartNew();
out_StatusCode = 0;
out_Body = "";
try
{
    var key = new System.Net.NetworkCredential("", in_ApiKey).Password;
    using (var http = new System.Net.Http.HttpClient())
    {
        http.Timeout = System.TimeSpan.FromSeconds(in_TimeoutSeconds > 0 ? in_TimeoutSeconds : 30);
        var url = in_BaseUrl.TrimEnd('/') + "/" + in_Path.TrimStart('/');
        var req = new System.Net.Http.HttpRequestMessage(new System.Net.Http.HttpMethod(in_Method.ToUpperInvariant()), url);
        req.Headers.Add("X-API-Key", key);
        req.Headers.Add("X-Actor", string.IsNullOrWhiteSpace(in_Actor) ? "uipath-robot" : in_Actor);
        req.Headers.Add("Accept", "application/json");
        if (!string.IsNullOrEmpty(in_JsonBody))
            req.Content = new System.Net.Http.StringContent(in_JsonBody, System.Text.Encoding.UTF8, "application/json");
        var resp = http.SendAsync(req).GetAwaiter().GetResult();
        out_StatusCode = (int)resp.StatusCode;
        out_Body = resp.Content.ReadAsStringAsync().GetAwaiter().GetResult();
    }
}
catch (System.Exception ex)
{
    // Timeout (TaskCanceledException), connection refused, DNS failure, etc.
    out_StatusCode = 0;
    out_Body = ex.GetType().Name + ": " + ex.Message;
}
finally
{
    out_ElapsedMs = (int)sw.ElapsedMilliseconds;
}
