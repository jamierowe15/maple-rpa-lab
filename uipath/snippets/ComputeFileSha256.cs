// @snippet ComputeFileSha256
// @where   MapleLoan.Dispatcher -> Main.xaml -> Invoke Code (Language: CSharp)
// @arg In  in_FilePath String
// @arg Out out_Sha256  String
// Fingerprint of the input manifest, written to the log and to every queue item
// so an auditor can prove exactly which file produced which transactions.
using (var sha = System.Security.Cryptography.SHA256.Create())
using (var fs = System.IO.File.OpenRead(in_FilePath))
{
    out_Sha256 = System.BitConverter.ToString(sha.ComputeHash(fs)).Replace("-", "").ToLowerInvariant();
}
