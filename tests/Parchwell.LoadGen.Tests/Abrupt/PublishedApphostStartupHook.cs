using System.Reflection;

// Loaded only by child processes of tests, through DOTNET_STARTUP_HOOKS. The runtime requires this type name,
// outside any namespace, so every test that needs a hook branches here.
internal static class StartupHook
{
    public static void Initialize()
    {
        // The producer subject's unhandled-exception test: it must run before the test runner attaches its handler.
        if (Environment.GetEnvironmentVariable(Parchwell.LoadGen.Tests.ProducerSubject.ProducerSubjectUnhandledExceptionHost.DirectoryVariable) is not null)
        {
            Parchwell.LoadGen.Tests.ProducerSubject.ProducerSubjectUnhandledExceptionHost.Run();
            Environment.Exit(1);
        }
        string? output = Environment.GetEnvironmentVariable("B10Abrupt__OutputRoot");
        if (output is not null && File.Exists(Path.Combine(output, "test-control.json")))
        {
            Parchwell.LoadGen.Tests.Abrupt.B10AbruptProcessHarness.Install(output);
            return;
        }
        Type command = Assembly.Load("Parchwell.LoadGen").GetType("Parchwell.LoadGen.Run.Abrupt.ChildCommand", throwOnError: true)!;
        command.GetMethod("ForRunningApphost", BindingFlags.Static | BindingFlags.NonPublic, Type.EmptyTypes)!.Invoke(null, null);
        Console.WriteLine("b10_abrupt_running_apphost_checked");
        Environment.Exit(0);
    }
}
