// @snippet MaskPII
// @where   MapleLoan.Common library -> Security\MaskPII.xaml -> Invoke Code (Language: CSharp)
// @arg In  in_Text   String
// @arg Out out_Masked String
// Masks personal / business identifiers before anything is written to a log,
// a queue item's progress, an Action Center task or a report.
var t = in_Text ?? "";
var rx = System.Text.RegularExpressions.RegexOptions.IgnoreCase;
// e-mail: keep the domain only
t = System.Text.RegularExpressions.Regex.Replace(t, @"[A-Z0-9._%+-]+@([A-Z0-9.-]+\.[A-Z]{2,})", "****@$1", rx);
// long account / card numbers (12-19 digits, spaces or dashes allowed): keep last 4
t = System.Text.RegularExpressions.Regex.Replace(t, @"\b(?:\d[ -]?){8,15}(\d{4})\b", "************$1");
// phone numbers like 416-555-0101 / (416) 555 0101 / 4165550101: keep last 4
t = System.Text.RegularExpressions.Regex.Replace(t, @"\(?\b\d{3}\)?[-. ]?\d{3}[-. ]?(\d{4})\b", "***-***-$1");
// 9-digit business numbers (and SIN-like numbers): keep last 3
t = System.Text.RegularExpressions.Regex.Replace(t, @"\b\d{6}(\d{3})\b", "******$1");
out_Masked = t;
