// Implements: work-contracts/WC-213-owner-memory-and-loop.md WC213-R006
// constitutional_basis: C-023, C-059

using System.Runtime.CompilerServices;

namespace Waooaw.BusinessPlatform.Tests;

/// <summary>
/// The Business Platform host refuses to start without `ProviderConnections:Meta:GraphVersion` (there is no default), so every test
/// host in this assembly starts with a synthetic version no Graph release has. A test that needs the missing case overrides it.
/// </summary>
internal static class Wc213GraphVersionTestHost
{
    public const string SyntheticVersion = "v99.0";

    [ModuleInitializer]
    internal static void Initialize() =>
        Environment.SetEnvironmentVariable(
            "ProviderConnections__Meta__GraphVersion",
            SyntheticVersion
        );
}
