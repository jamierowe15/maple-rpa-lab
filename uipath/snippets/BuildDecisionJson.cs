// @snippet BuildDecisionJson
// @where   MapleLoan.Performer and MapleLoan.ReviewOrchestrator -> Invoke Code (Language: CSharp)
// @arg In  in_Decision String
// @arg In  in_Comment  String
// @arg Out out_Json    String
// Body for PATCH /api/v1/loan-applications/{id}/decision
var comment = in_Comment ?? "";
if (comment.Length > 500) comment = comment.Substring(0, 500);
out_Json = System.Text.Json.JsonSerializer.Serialize(new System.Collections.Generic.Dictionary<string, string>
{
    { "decision", in_Decision },
    { "comment", comment }
});
