// @snippet ClassifyApiStatus
// @where   MapleLoan.Common library -> Api\ClassifyApiResponse.xaml -> Invoke Code (Language: CSharp)
// @arg In  in_StatusCode Int32
// @arg In  in_Body       String
// @arg In  in_Operation  String
// @arg Out out_Category  String
// @arg Out out_Message   String
// Turns an HTTP result into OK / BUSINESS / SYSTEM. The workflow then throws
// BusinessRuleException for BUSINESS and Exception for SYSTEM, so REFramework
// retries only what a retry can fix.
//   0 / 5xx / 429        -> SYSTEM   (outage, timeout, throttling: retry later)
//   401 / 403            -> SYSTEM   (wrong or expired credential: retrying each item will not help,
//                                     MaxConsecutiveSystemExceptions stops the job so a human fixes the asset)
//   400 / 404 / 409 / 422 -> BUSINESS (the data is wrong: a retry gives the same answer)
//   2xx                  -> OK
var body = in_Body ?? "";
if (body.Length > 300) body = body.Substring(0, 300) + "...";
var op = string.IsNullOrWhiteSpace(in_Operation) ? "Maple API call" : in_Operation;
if (in_StatusCode >= 200 && in_StatusCode < 300)
{
    out_Category = "OK";
    out_Message = op + " succeeded (" + in_StatusCode + ")";
}
else if (in_StatusCode == 0 || in_StatusCode >= 500 || in_StatusCode == 429)
{
    out_Category = "SYSTEM";
    out_Message = op + " failed - core banking unavailable (" + in_StatusCode + "): " + body;
}
else if (in_StatusCode == 401 || in_StatusCode == 403)
{
    out_Category = "SYSTEM";
    out_Message = op + " was refused (" + in_StatusCode + ") - check the API key credential asset and role";
}
else
{
    out_Category = "BUSINESS";
    out_Message = op + " rejected by core banking (" + in_StatusCode + "): " + body;
}
