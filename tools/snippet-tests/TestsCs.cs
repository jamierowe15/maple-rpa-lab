using System;

public static class TestsCs
{
    static int failures = 0, passed = 0;

    static void Check(bool ok, string name)
    {
        if (ok) { passed++; Console.WriteLine("  PASS " + name); }
        else { failures++; Console.WriteLine("  FAIL " + name); }
    }

    static (bool valid, string errors, decimal amount, int term) Validate(string id, string cust, string amt, string term, string rev)
    {
        bool v = false; string e = null; decimal a = 0; int t = 0; decimal r = 0;
        Snippets.ValidateApplication(id, cust, amt, term, rev, ref v, ref e, ref a, ref t, ref r);
        return (v, e, a, t);
    }

    static string Mask(string s) { string o = null; Snippets.MaskPII(s, ref o); return o; }

    static (string route, string reason) Route(decimal amount, int risk)
    {
        string r = null, why = null;
        Snippets.RouteDecision(amount, risk, 250000m, 60, 85, ref r, ref why);
        return (r, why);
    }

    public static int Main()
    {
        Console.WriteLine("ValidateApplication");
        var ok = Validate("MPL-260001", "C10001", "120000", "60", "480000");
        Check(ok.valid && ok.amount == 120000m && ok.term == 60, "valid row passes");
        Check(Validate("MPL-260001", "C10001", "$120,000.00", "60", "$480,000.00").valid, "currency formatting accepted");
        Check(Validate("MPL-26A018", "C10002", "25000", "24", "300000").errors.Contains("application ID format"), "bad application id");
        Check(Validate("MPL-260016", "C10015", "", "60", "800000").errors.Contains("amount missing"), "blank amount");
        Check(Validate("MPL-260017", "C10001", "-5000", "24", "480000").errors.Contains("amount out of range"), "negative amount");
        Check(Validate("MPL-260019", "C10005", "60000", "200", "600000").errors.Contains("term out of range"), "term too long");
        Check(Validate("MPL-260019", "C10005", "60000", "12.5", "600000").errors.Contains("term not a whole number"), "fractional term");
        Check(Validate("MPL-260019", "C1", "60000", "12", "0").errors.Contains("customer ID format"), "bad customer id");

        Console.WriteLine("MaskPII");
        var masked = Mask("Email owner@northline-bakery.example, phone 416-555-0101, BN 812345671, card 4111 1111 1111 1111");
        Check(!masked.Contains("owner@") && masked.Contains("****@northline-bakery.example"), "email masked");
        Check(!masked.Contains("416-555") && masked.Contains("***-***-0101"), "phone masked");
        Check(!masked.Contains("812345671") && masked.Contains("******671"), "business number masked");
        Check(!masked.Contains("4111 1111") && masked.Contains("1111"), "card masked");
        Check(Mask("Application MPL-260001 amount $120,000.00") == "Application MPL-260001 amount $120,000.00", "non-PII untouched");

        Console.WriteLine("ExtractPdfFields");
        foreach (var text in new[] {
            "Application ID:\nMPL-260001\nCustomer ID:\nC10001\nRequested Amount:\n$120,000.00\nTerm (months):\n60\n",
            "Application ID: MPL-260001\r\nCustomer ID: C10001\r\nRequested Amount: $120,000.00\r\nTerm (months): 60\r\n" })
        {
            string aid = null, cid = null; decimal amt = 0; int term = 0, found = 0;
            Snippets.ExtractPdfFields(text, ref aid, ref cid, ref amt, ref term, ref found);
            Check(aid == "MPL-260001" && cid == "C10001" && amt == 120000m && term == 60 && found == 4,
                  "fields extracted (" + (text.Contains("\r") ? "same line" : "next line") + ")");
        }
        {
            string aid = null, cid = null; decimal amt = 0; int term = 0, found = 0;
            Snippets.ExtractPdfFields("nothing useful here", ref aid, ref cid, ref amt, ref term, ref found);
            Check(found == 0 && aid == "", "empty text -> zero fields");
        }

        Console.WriteLine("RouteDecision");
        Check(Route(120000m, 20).route == "AutoApproved", "low risk small amount -> auto");
        Check(Route(400000m, 20).route == "PendingReview", "large amount -> review");
        Check(Route(90000m, 70).route == "PendingReview", "risk 70 -> review");
        Check(Route(60000m, 85).route == "Declined", "risk 85 -> declined");
        Check(Route(750000m, 99).route == "Declined", "decline beats review");

        Console.WriteLine("BuildApplicationJson / BuildDecisionJson");
        {
            string json = null;
            Snippets.BuildApplicationJson("MPL-260001", "C10001", "Joe's \"Best\" Bakery", 120000m, 60, 480000m, "Ovens", "MPL-260001.pdf", ref json);
            var doc = System.Text.Json.JsonDocument.Parse(json).RootElement;
            Check(doc.GetProperty("business_name").GetString() == "Joe's \"Best\" Bakery", "quotes survive (no JSON injection)");
            Check(doc.GetProperty("amount").GetDecimal() == 120000m && doc.GetProperty("term_months").GetInt32() == 60, "numbers stay numbers");
            string dj = null;
            Snippets.BuildDecisionJson("PendingReview", new string('x', 600), ref dj);
            var d = System.Text.Json.JsonDocument.Parse(dj).RootElement;
            Check(d.GetProperty("decision").GetString() == "PendingReview" && d.GetProperty("comment").GetString().Length == 500, "decision json, comment capped");
        }

        Console.WriteLine("ClassifyApiStatus");
        foreach (var (codeIn, expected) in new[] { (200, "OK"), (201, "OK"), (0, "SYSTEM"), (503, "SYSTEM"), (429, "SYSTEM"),
                                                    (401, "SYSTEM"), (403, "SYSTEM"), (404, "BUSINESS"), (409, "BUSINESS"), (422, "BUSINESS") })
        {
            string cat = null, msg = null;
            Snippets.ClassifyApiStatus(codeIn, "{}", "GET customer", ref cat, ref msg);
            Check(cat == expected, codeIn + " -> " + expected);
        }

        Console.WriteLine("ComputeFileSha256");
        var tmp = System.IO.Path.GetTempFileName();
        System.IO.File.WriteAllText(tmp, "abc");
        string sha = null; Snippets.ComputeFileSha256(tmp, ref sha);
        Check(sha == "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad", "sha256('abc')");

        Console.WriteLine("CallMapleApi");
        var baseUrl = Environment.GetEnvironmentVariable("MAPLE_TEST_BASE_URL");
        var botKey = Environment.GetEnvironmentVariable("MAPLE_TEST_BOT_KEY");
        var secure = new System.Net.NetworkCredential("", botKey ?? "x").SecurePassword;
        int code = -1, ms = 0; string body = null;
        Snippets.CallMapleApi("http://127.0.0.1:1", "GET", "/health", "", secure, "harness", 3, ref code, ref body, ref ms);
        Check(code == 0 && body.Length > 0, "connection refused -> status 0, no exception");
        if (string.IsNullOrEmpty(baseUrl))
        {
            Console.WriteLine("  SKIP live API tests (set MAPLE_TEST_BASE_URL and MAPLE_TEST_BOT_KEY)");
        }
        else
        {
            Snippets.CallMapleApi(baseUrl, "GET", "/api/v1/customers/C10001", "", secure, "harness", 10, ref code, ref body, ref ms);
            Check(code == 200 && body.Contains("C10001") && !body.Contains("812345671"), "GET customer 200, masked");
            Snippets.CallMapleApi(baseUrl, "GET", "/api/v1/customers/C19999", "", secure, "harness", 10, ref code, ref body, ref ms);
            Check(code == 404, "unknown customer 404");
            var json = "{\"application_id\":\"MPL-999001\",\"customer_id\":\"C10001\",\"business_name\":\"Northline Bakery Ltd.\",\"amount\":50000,\"term_months\":36,\"annual_revenue\":480000,\"purpose\":\"harness\"}";
            Snippets.CallMapleApi(baseUrl, "POST", "/api/v1/loan-applications", json, secure, "harness", 10, ref code, ref body, ref ms);
            Check(code == 201 || code == 200, "POST application 201/200 (replay)");
            var bad = new System.Net.NetworkCredential("", "wrong-key").SecurePassword;
            Snippets.CallMapleApi(baseUrl, "GET", "/api/v1/customers/C10001", "", bad, "harness", 10, ref code, ref body, ref ms);
            Check(code == 401, "bad key 401");
        }

        Console.WriteLine($"\nC# snippets: {passed} passed, {failures} failed");
        return failures == 0 ? 0 : 1;
    }
}
