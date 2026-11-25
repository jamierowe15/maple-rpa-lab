// @snippet ExtractPdfFields
// @where   MapleLoan.Common library -> Documents\ExtractPdfFields.xaml -> Invoke Code (Language: CSharp)
// @arg In  in_PdfText        String
// @arg Out out_ApplicationId String
// @arg Out out_CustomerId    String
// @arg Out out_Amount        Decimal
// @arg Out out_TermMonths    Int32
// @arg Out out_FieldsFound   Int32
// Fallback extractor used when Document Understanding is switched off
// (Config "UseDocumentUnderstanding" = False). Works whether "Read PDF Text"
// puts each value on the same line as its label or on the next line.
var text = in_PdfText ?? "";
var opts = System.Text.RegularExpressions.RegexOptions.IgnoreCase;
System.Func<string, string> Field = label =>
{
    var m = System.Text.RegularExpressions.Regex.Match(text, System.Text.RegularExpressions.Regex.Escape(label) + @":[ \t]*\r?\n?[ \t]*([^\r\n]+)", opts);
    return m.Success ? m.Groups[1].Value.Trim() : "";
};
var culture = System.Globalization.CultureInfo.InvariantCulture;
out_FieldsFound = 0;

out_ApplicationId = Field("Application ID");
if (out_ApplicationId != "") out_FieldsFound++;
out_CustomerId = Field("Customer ID");
if (out_CustomerId != "") out_FieldsFound++;

out_Amount = 0m;
var amountText = Field("Requested Amount").Replace("$", "").Replace(",", "");
if (decimal.TryParse(amountText, System.Globalization.NumberStyles.Number, culture, out out_Amount)) out_FieldsFound++;

out_TermMonths = 0;
int term;
if (int.TryParse(Field("Term (months)"), out term)) { out_TermMonths = term; out_FieldsFound++; }
