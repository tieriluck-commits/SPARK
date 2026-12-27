
using System;
using System.IO;
using System.IO.Compression;
using System.Runtime.InteropServices;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Interop;
using System.Windows.Media;
using Microsoft.Win32;

namespace SparkInstaller;

public partial class MainWindow : Window
{
    private static readonly string ThemeFile = Path.Combine(
        Environment.GetFolderPath(Environment.SpecialFolder.ApplicationData),
        "SPARK", "installer-theme.txt");

    private bool _dark;

    [DllImport("dwmapi.dll")]
    private static extern int DwmSetWindowAttribute(
        IntPtr hwnd, int attribute, ref int value, int size);

    [DllImport("user32.dll", CharSet = CharSet.Unicode, SetLastError = true)]
    private static extern IntPtr SendMessageTimeout(
        IntPtr hWnd, uint msg, UIntPtr wParam, string lParam,
        uint flags, uint timeout, out UIntPtr result);

    private const uint WM_SETTINGCHANGE = 0x001A;
    private const uint SMTO_ABORTIFHUNG = 0x0002;

    public MainWindow()
    {
        InitializeComponent();
        UpdateLocationInfo();
        (LoadDarkPreference() ? DarkChoice : LightChoice).IsChecked = true;
    }

    protected override void OnSourceInitialized(EventArgs e)
    {
        base.OnSourceInitialized(e);
        PaintTitleBar();
    }

    private void Theme_Checked(object sender, RoutedEventArgs e)
    {
        _dark = sender == DarkChoice;
        string name = _dark ? "Dark" : "Light";

        Resources.MergedDictionaries[0] = new ResourceDictionary
        {
            Source = new Uri(
                $"/SparkInstaller;component/Themes/{name}.xaml",
                UriKind.Relative)
        };

        PaintTitleBar();

        if (IsLoaded)
        {
            try
            {
                Directory.CreateDirectory(Path.GetDirectoryName(ThemeFile)!);
                File.WriteAllText(ThemeFile, name);
            }
            catch (Exception ex) when (
                ex is IOException or UnauthorizedAccessException)
            {
            }
        }
    }

    private static bool LoadDarkPreference()
    {
        try
        {
            if (File.Exists(ThemeFile))
                return File.ReadAllText(ThemeFile).Trim() == "Dark";
        }
        catch (Exception ex) when (
            ex is IOException or UnauthorizedAccessException)
        {
        }

        object? light = Registry.GetValue(
            @"HKEY_CURRENT_USER\Software\Microsoft\Windows\CurrentVersion\Themes\Personalize",
            "AppsUseLightTheme", 1);

        return light is int value && value == 0;
    }

    private void PaintTitleBar()
    {
        IntPtr handle = new WindowInteropHelper(this).Handle;

        if (handle == IntPtr.Zero)
            return;

        int dark = _dark ? 1 : 0;
        DwmSetWindowAttribute(handle, 20, ref dark, sizeof(int));

        if (TryFindResource("Bg") is SolidColorBrush brush)
        {
            int color = brush.Color.R
                | (brush.Color.G << 8)
                | (brush.Color.B << 16);

            DwmSetWindowAttribute(handle, 35, ref color, sizeof(int));
        }
    }

    private void Browse_Click(object sender, RoutedEventArgs e)
    {
        var dialog = new OpenFolderDialog
        {
            Title = "Choose SPARK installation folder",
            Multiselect = false
        };

        if (dialog.ShowDialog() == true)
            InstallPathTextBox.Text = dialog.FolderName;
    }

    private void InstallPath_TextChanged(
        object sender, TextChangedEventArgs e)
    {
        UpdateLocationInfo();
    }

    private void UpdateLocationInfo()
    {
        if (FreeSpaceText is null ||
            InstallButton is null ||
            StatusText is null)
            return;

        string path = InstallPathTextBox.Text.Trim();
        bool valid = Path.IsPathFullyQualified(path);
        string info = "";

        if (valid)
        {
            try
            {
                var drive = new DriveInfo(Path.GetPathRoot(path)!);
                double gigabytes =
                    drive.AvailableFreeSpace / (1024d * 1024 * 1024);

                info = $"{gigabytes:N1} GB free on {drive.Name}";
            }
            catch (Exception ex) when (
                ex is ArgumentException
                or IOException
                or UnauthorizedAccessException)
            {
                valid = path.StartsWith(
                    @"\\", StringComparison.Ordinal);
            }
        }

        FreeSpaceText.Text = valid
            ? info
            : "Enter a valid folder path.";

        InstallButton.IsEnabled = valid;
        StatusText.Text = "";
    }

    private void Cancel_Click(object sender, RoutedEventArgs e)
    {
        Close();
    }

    private async void Install_Click(object sender, RoutedEventArgs e)
    {
        string installPath = InstallPathTextBox.Text.Trim();

        InstallButton.IsEnabled = false;
        InstallPathTextBox.IsEnabled = false;
        InstallProgress.Visibility = Visibility.Visible;
        InstallProgress.Value = 0;
        StatusText.Text = "Preparing installation...";

        try
        {
            installPath = Path.GetFullPath(installPath);
            Directory.CreateDirectory(installPath);

            StatusText.Text = "Installing SPARK...";

            Uri runtimeUri = new(
                "pack://application:,,,/SparkInstaller;component/Runtime/spark.exe");

            var runtimeResource = Application.GetResourceStream(runtimeUri);

            if (runtimeResource is null)
                throw new FileNotFoundException(
                    "The SPARK runtime resource was not found.");

            string executablePath = Path.Combine(installPath, "spark.exe");

            using (runtimeResource.Stream)
            using (var output = new FileStream(
                executablePath, FileMode.Create, FileAccess.Write,
                FileShare.None, 81920, true))
            {
                var input = runtimeResource.Stream;
                long totalBytes = input.CanSeek ? input.Length : -1;
                long copiedBytes = 0;
                byte[] buffer = new byte[81920];

                while (true)
                {
                    int read = await input.ReadAsync(buffer.AsMemory());

                    if (read == 0)
                        break;

                    await output.WriteAsync(buffer.AsMemory(0, read));
                    copiedBytes += read;

                    if (totalBytes > 0)
                    {
                        InstallProgress.Value =
                            copiedBytes * 35d / totalBytes;

                        StatusText.Text =
                            $"Installing SPARK... {InstallProgress.Value:0}%";
                    }
                }
            }

            StatusText.Text = "Installing examples...";

            Uri exampleUri = new(
                "pack://application:,,,/SparkInstaller;component/Examples/hello.spark");

            var exampleResource = Application.GetResourceStream(exampleUri);

            if (exampleResource is null)
                throw new FileNotFoundException(
                    "The hello.spark example resource was not found.");

            string examplesDirectory = Path.Combine(installPath, "examples");
            Directory.CreateDirectory(examplesDirectory);

            string examplePath = Path.Combine(examplesDirectory, "hello.spark");

            using (exampleResource.Stream)
            using (var exampleOutput = new FileStream(
                examplePath, FileMode.Create, FileAccess.Write))
            {
                await exampleResource.Stream.CopyToAsync(exampleOutput);
            }

            StatusText.Text = "Installing SPARK Studio...";

            string studioDirectory = Path.Combine(installPath, "Studio");
            Directory.CreateDirectory(studioDirectory);

            Uri studioUri = new(
                "pack://application:,,,/SparkInstaller;component/Studio/SPARKStudio.exe");

            var studioResource = Application.GetResourceStream(studioUri);

            if (studioResource is null)
                throw new FileNotFoundException(
                    "The SPARK Studio executable resource was not found.");

            string studioExecutable = Path.Combine(
                studioDirectory, "SPARKStudio.exe");

            using (studioResource.Stream)
            using (var studioOutput = new FileStream(
                studioExecutable, FileMode.Create, FileAccess.Write,
                FileShare.None, 81920, true))
            {
                await studioResource.Stream.CopyToAsync(studioOutput);
            }

            StatusText.Text = "Extracting SPARK Studio dependencies...";

            Uri zipUri = new(
                "pack://application:,,,/SparkInstaller;component/Studio/studio-internal.zip");

            var zipResource = Application.GetResourceStream(zipUri);

            if (zipResource is null)
                throw new FileNotFoundException(
                    "The SPARK Studio dependencies archive was not found.");

            string internalDirectory = Path.Combine(
                studioDirectory, "_internal");

            Directory.CreateDirectory(internalDirectory);

            using (zipResource.Stream)
            {
                ZipFile.ExtractToDirectory(
                    zipResource.Stream,
                    internalDirectory,
                    overwriteFiles: true);
            }

            StatusText.Text = "Installing SPARK icon...";

            Uri iconUri = new(
                "pack://application:,,,/SparkInstaller;component/Assets/spark.ico");

            var iconResource = Application.GetResourceStream(iconUri);

            if (iconResource is null)
                throw new FileNotFoundException(
                    "The SPARK icon resource was not found.");

            string iconPath = Path.Combine(studioDirectory, "spark.ico");

            using (iconResource.Stream)
            using (var iconOutput = new FileStream(
                iconPath, FileMode.Create, FileAccess.Write))
            {
                await iconResource.Stream.CopyToAsync(iconOutput);
            }

            StatusText.Text = "Creating shortcuts...";

            CreateStudioShortcuts(studioExecutable, studioDirectory, iconPath);

            InstallProgress.Value = 90;

            StatusText.Text = "Configuring SPARK...";

            if (PathCheckBox.IsChecked == true)
                AddToUserPath(installPath);

            InstallProgress.Value = 100;
            StatusText.Text = "Installation completed!";

            MessageBox.Show(
                "SPARK 0.4.0 and SPARK Studio have been installed successfully.",
                "SPARK Setup",
                MessageBoxButton.OK,
                MessageBoxImage.Information);

            Close();
        }
        catch (Exception ex)
        {
            StatusText.Text = "Installation failed.";

            MessageBox.Show(
                $"SPARK could not be installed.\n\n{ex.Message}",
                "Installation Error",
                MessageBoxButton.OK,
                MessageBoxImage.Error);

            InstallButton.IsEnabled = true;
            InstallPathTextBox.IsEnabled = true;
            InstallProgress.Visibility = Visibility.Collapsed;
        }
    }

    private static void CreateStudioShortcuts(
        string executablePath,
        string workingDirectory,
        string iconPath)
    {
        string startMenu = Path.Combine(
            Environment.GetFolderPath(Environment.SpecialFolder.Programs),
            "SPARK");

        string desktop = Environment.GetFolderPath(
            Environment.SpecialFolder.DesktopDirectory);

        Directory.CreateDirectory(startMenu);
        Directory.CreateDirectory(desktop);

        CreateShortcut(
            Path.Combine(startMenu, "SPARK Studio.lnk"),
            executablePath,
            workingDirectory,
            iconPath);

        CreateShortcut(
            Path.Combine(desktop, "SPARK Studio.lnk"),
            executablePath,
            workingDirectory,
            iconPath);
    }

    private static void CreateShortcut(
        string shortcutPath,
        string executablePath,
        string workingDirectory,
        string iconPath)
    {
        Type? shellType = Type.GetTypeFromProgID("WScript.Shell");

        if (shellType is null)
            throw new InvalidOperationException(
                "Windows Script Host is not available.");

        object? shell = Activator.CreateInstance(shellType);

        if (shell is null)
            throw new InvalidOperationException(
                "Could not create the Windows shortcut service.");

        try
        {
            dynamic shortcut = shellType.InvokeMember(
                "CreateShortcut",
                System.Reflection.BindingFlags.InvokeMethod,
                null,
                shell,
                new object[] { shortcutPath })!;

            shortcut.TargetPath = executablePath;
            shortcut.WorkingDirectory = workingDirectory;
            shortcut.IconLocation = iconPath + ",0";
            shortcut.Description = "SPARK Studio";
            shortcut.Save();
        }
        finally
        {
            if (Marshal.IsComObject(shell))
                Marshal.ReleaseComObject(shell);
        }
    }

    private static void AddToUserPath(string installPath)
    {
        string? currentPath = Environment.GetEnvironmentVariable(
            "Path", EnvironmentVariableTarget.User);

        string normalizedPath = Path.GetFullPath(installPath)
            .TrimEnd(Path.DirectorySeparatorChar);

        if (!string.IsNullOrWhiteSpace(currentPath))
        {
            string[] entries = currentPath.Split(
                Path.PathSeparator,
                StringSplitOptions.RemoveEmptyEntries);

            foreach (string entry in entries)
            {
                try
                {
                    string existing = Path.GetFullPath(
                        entry.Trim().Trim('"'))
                        .TrimEnd(Path.DirectorySeparatorChar);

                    if (string.Equals(
                        existing, normalizedPath,
                        StringComparison.OrdinalIgnoreCase))
                        return;
                }
                catch (Exception ex) when (
                    ex is ArgumentException
                    or IOException
                    or NotSupportedException)
                {
                }
            }
        }

        string updatedPath = string.IsNullOrWhiteSpace(currentPath)
            ? normalizedPath
            : currentPath.TrimEnd(Path.PathSeparator)
                + Path.PathSeparator
                + normalizedPath;

        Environment.SetEnvironmentVariable(
            "Path", updatedPath, EnvironmentVariableTarget.User);

        SendMessageTimeout(
            new IntPtr(0xffff),
            WM_SETTINGCHANGE,
            UIntPtr.Zero,
            "Environment",
            SMTO_ABORTIFHUNG,
            5000,
            out _);
    }
}
