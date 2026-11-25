// @snippet RouteDecision
// @where   MapleLoan.Performer -> Workflows\RouteDecision.xaml -> Invoke Code (Language: CSharp)
// @arg In  in_Amount               Decimal
// @arg In  in_RiskScore            Int32
// @arg In  in_ReviewAmountThreshold Decimal
// @arg In  in_RiskReviewThreshold  Int32
// @arg In  in_RiskDeclineThreshold Int32
// @arg Out out_Route               String
// @arg Out out_Reason              String
// Thresholds come from Orchestrator assets, so the business can change them
// without a new package version.
if (in_RiskScore >= in_RiskDeclineThreshold)
{
    out_Route = "Declined";
    out_Reason = "Risk score " + in_RiskScore + " >= decline threshold " + in_RiskDeclineThreshold;
}
else if (in_Amount > in_ReviewAmountThreshold)
{
    out_Route = "PendingReview";
    out_Reason = "Amount " + in_Amount.ToString("C0", System.Globalization.CultureInfo.GetCultureInfo("en-CA")) + " above review threshold";
}
else if (in_RiskScore >= in_RiskReviewThreshold)
{
    out_Route = "PendingReview";
    out_Reason = "Risk score " + in_RiskScore + " >= review threshold " + in_RiskReviewThreshold;
}
else
{
    out_Route = "AutoApproved";
    out_Reason = "Within auto-approval limits";
}
