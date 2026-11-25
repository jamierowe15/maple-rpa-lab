"""Compile-and-test harness for the UiPath Invoke Code snippets.

UiPath's Invoke Code activity compiles the code you paste as the BODY of a
method whose parameters are the activity's arguments (In = by value,
Out/In-Out = by reference). This script does the same thing outside Studio:
it reads each snippet's @arg header, wraps the body in a method with those
parameters, and builds a C# and a VB.NET console project that call the
methods with test cases (TestsCs.cs / TestsVb.vb). CI runs it on every push.

    python tools/snippet-tests/build_harness.py && dotnet run --project tools/snippet-tests/gen/cs
"""
from __future__ import annotations

import re
import shutil
from pathlib import Path

HERE = Path(__file__).resolve().parent
SNIPPETS = HERE.parents[1] / "uipath" / "snippets"
GEN = HERE / "gen"

CS_TYPES = {"String": "string", "Boolean": "bool", "Decimal": "decimal", "Int32": "int"}
ARG_RE = re.compile(r"^\s*(?://|')\s*@arg\s+(In|Out|InOut)\s+(\w+)\s+(.+?)\s*$")


def parse(path: Path):
    args, body = [], []
    for line in path.read_text(encoding="utf-8").splitlines():
        m = ARG_RE.match(line)
        if m:
            args.append((m.group(1), m.group(2), m.group(3)))
        else:
            body.append(line)
    return path.stem, args, "\n".join(body)


def cs_method(name, args, body) -> str:
    params = []
    for direction, arg, typ in args:
        t = CS_TYPES.get(typ, typ)
        params.append(f"{t} {arg}" if direction == "In" else f"ref {t} {arg}")
    indented = "\n".join("        " + l for l in body.splitlines())
    return f"    public static void {name}({', '.join(params)})\n    {{\n{indented}\n    }}\n"


def vb_method(name, args, body) -> str:
    params = []
    for direction, arg, typ in args:
        params.append(f"{'ByVal' if direction == 'In' else 'ByRef'} {arg} As {typ}")
    indented = "\n".join("        " + l for l in body.splitlines())
    return f"    Public Sub {name}({', '.join(params)})\n{indented}\n    End Sub\n"


CSPROJ = """<Project Sdk="Microsoft.NET.Sdk">
  <PropertyGroup>
    <OutputType>Exe</OutputType>
    <TargetFramework>net8.0</TargetFramework>
    <Nullable>disable</Nullable>
    <ImplicitUsings>disable</ImplicitUsings>
    <TreatWarningsAsErrors>false</TreatWarningsAsErrors>
    {extra}
  </PropertyGroup>
</Project>
"""


def main() -> None:
    if GEN.exists():
        shutil.rmtree(GEN)
    (GEN / "cs").mkdir(parents=True)
    (GEN / "vb").mkdir(parents=True)

    cs_methods = [cs_method(*parse(p)) for p in sorted(SNIPPETS.glob("*.cs"))]
    vb_methods = [vb_method(*parse(p)) for p in sorted(SNIPPETS.glob("*.vb"))]

    # Only "using System;" on purpose: every snippet must fully-qualify the rest,
    # so it compiles no matter which imports the UiPath project has.
    (GEN / "cs" / "Snippets.g.cs").write_text(
        "using System;\n\npublic static class Snippets\n{\n" + "\n".join(cs_methods) + "}\n", encoding="utf-8")
    (GEN / "vb" / "Snippets.g.vb").write_text(
        "Imports System\n\nPublic Module Snippets\n" + "\n".join(vb_methods) + "End Module\n", encoding="utf-8")

    shutil.copy(HERE / "TestsCs.cs", GEN / "cs" / "TestsCs.cs")
    shutil.copy(HERE / "TestsVb.vb", GEN / "vb" / "TestsVb.vb")
    (GEN / "cs" / "SnippetTests.csproj").write_text(CSPROJ.format(extra=""), encoding="utf-8")
    (GEN / "vb" / "SnippetTestsVb.vbproj").write_text(
        CSPROJ.format(extra="<RootNamespace>SnippetTestsVb</RootNamespace><OptionStrict>Off</OptionStrict><StartupObject>SnippetTestsVb.TestsVb</StartupObject>"),
        encoding="utf-8")
    print(f"Generated {len(cs_methods)} C# and {len(vb_methods)} VB snippet wrappers in {GEN}")


if __name__ == "__main__":
    main()
