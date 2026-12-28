# C# / .NET verification notes (L2)

The [C# engineering rule index](dotnet-analyzer-rules.md) organizes coding and
design guidance by topic and links to sources and verification methods.

Starting references for C#-specific verification. These are candidates to
evaluate per project, not globally enabled rules.

| Layer | Candidate tools | Notes |
| --- | --- | --- |
| Types/nullability | C# compiler, nullable reference types, warnings-as-errors | Baseline first; tune per project. |
| Roslyn analyzers | built-in CA rules, custom analyzers | Start with low-noise rules tied to real defect patterns. |
| Architecture tests | ArchUnitNET, NetArchTest | Encode dependency boundaries already documented by the project. |
| Custom pattern rules | Semgrep / ast-grep | Good for project-specific forbidden APIs/output channels. |
| Tests | xUnit, mutation testing (Stryker.NET) | Mutation testing only after meaningful test baseline. |
| Runtime | existing smoke/integration harnesses in disposable env | No admin/service/VM tests as automatic review gates. |

Concrete project contracts, such as AiTrust Desktop Sensor's CA2016 error and
HookManagement dependency boundary, belong to that project's L3 assets/profile.
