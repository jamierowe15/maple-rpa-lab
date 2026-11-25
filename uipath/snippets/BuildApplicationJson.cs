// @snippet BuildApplicationJson
// @where   MapleLoan.Performer -> Process.xaml (or the library) -> Invoke Code (Language: CSharp)
// @arg In  in_ApplicationId String
// @arg In  in_CustomerId    String
// @arg In  in_BusinessName  String
// @arg In  in_Amount        Decimal
// @arg In  in_TermMonths    Int32
// @arg In  in_AnnualRevenue Decimal
// @arg In  in_Purpose       String
// @arg In  in_SourceFile    String
// @arg Out out_Json         String
// Builds the POST /api/v1/loan-applications body with a JSON serializer.
// Never build JSON by gluing strings together: a business name containing a
// quote (e.g. Joe's "Best" Bakery) would break the request or inject fields.
var body = new System.Collections.Generic.Dictionary<string, object>
{
    { "application_id", in_ApplicationId },
    { "customer_id", in_CustomerId },
    { "business_name", in_BusinessName },
    { "amount", in_Amount },
    { "term_months", in_TermMonths },
    { "annual_revenue", in_AnnualRevenue },
    { "purpose", in_Purpose },
    { "source_file", in_SourceFile }
};
out_Json = System.Text.Json.JsonSerializer.Serialize(body);
