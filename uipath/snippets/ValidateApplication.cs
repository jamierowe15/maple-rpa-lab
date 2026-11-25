// @snippet ValidateApplication
// @where   MapleLoan.Common library -> Validation\ValidateApplication.xaml -> Invoke Code (Language: CSharp)
// @arg In  in_ApplicationId  String
// @arg In  in_CustomerId     String
// @arg In  in_Amount         String
// @arg In  in_TermMonths     String
// @arg In  in_AnnualRevenue  String
// @arg Out out_IsValid       Boolean
// @arg Out out_Errors        String
// @arg Out out_Amount        Decimal
// @arg Out out_TermMonths    Int32
// @arg Out out_AnnualRevenue Decimal
// Business validation for one loan application. Never throws: the caller decides
// what to do (Process.xaml throws a BusinessRuleException when out_IsValid = false).
var errors = new System.Collections.Generic.List<string>();
var culture = System.Globalization.CultureInfo.InvariantCulture;
var styles = System.Globalization.NumberStyles.Number | System.Globalization.NumberStyles.AllowCurrencySymbol;

System.Func<string, string> Clean = s => (s ?? "").Replace("$", "").Replace(",", "").Trim();

if (!System.Text.RegularExpressions.Regex.IsMatch((in_ApplicationId ?? "").Trim(), @"^MPL-\d{6}$"))
    errors.Add("application ID format");
if (!System.Text.RegularExpressions.Regex.IsMatch((in_CustomerId ?? "").Trim(), @"^C\d{5}$"))
    errors.Add("customer ID format");

out_Amount = 0m;
if (string.IsNullOrWhiteSpace(in_Amount))
    errors.Add("amount missing");
else if (!decimal.TryParse(Clean(in_Amount), styles, culture, out out_Amount))
    errors.Add("amount not a number");
else if (out_Amount < 5000m || out_Amount > 2000000m)
    errors.Add("amount out of range");

out_TermMonths = 0;
decimal termValue;
if (!decimal.TryParse(Clean(in_TermMonths), styles, culture, out termValue) || termValue != System.Math.Floor(termValue))
    errors.Add("term not a whole number");
else
{
    out_TermMonths = (int)termValue;
    if (out_TermMonths < 6 || out_TermMonths > 120)
        errors.Add("term out of range");
}

out_AnnualRevenue = 0m;
if (!decimal.TryParse(Clean(in_AnnualRevenue), styles, culture, out out_AnnualRevenue) || out_AnnualRevenue <= 0m)
    errors.Add("annual revenue missing or not positive");

out_IsValid = errors.Count == 0;
out_Errors = string.Join("; ", errors);
