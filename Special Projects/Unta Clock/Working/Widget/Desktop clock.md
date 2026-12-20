# Meridian Clock on Windows

The clock runs from the current account’s %LOCALAPPDATA%\Programs\Meridian Clock\Meridian Clock.exe. Its shortcut in the Windows Startup folder starts it at sign-in. The project copy is in Special Projects\Unta Clock. The executable contains the faces and lunar calculations. It runs offline.

Right-click the clock itself to switch between Meridian and Porcelain. The choice, size and stacking preference are saved in %LOCALAPPDATA%\Meridian Clock\settings.txt. The first run uses Meridian, medium size and normal window stacking. The clock follows the primary display with a 16-unit margin inside the work area. Windows scales the margin and the 180, 240 and 320-unit sizes with the display.

Click the clock icon in the notification area to bring it forward. The icon may be under the hidden icons arrow. Right-click that icon to change size, keep the clock above other windows or exit. Launching the shortcut again brings the existing clock forward.

To stop automatic startup, open shell:startup in the Windows Run dialog and remove Meridian Clock.lnk. To uninstall, exit using the notification icon, remove the shortcut, then remove the installed executable. The preferences can be left in place or discarded.

## Rebuild

Run Build.ps1 here with Visual Studio 2022 and the .NET Framework installed. The saved layers are sufficient. To update from the gallery, rebuild clock-core.js with build.cjs in the parent folder, then use Build.ps1 -RefreshArtwork with Playwright, a Chromium shell and ImageMagick. CHROME_PATH overrides the local shell. The MIT-licensed C# [Astronomy Engine 2.1.19](https://github.com/cosinekitty/astronomy/blob/v2.1.19/source/csharp/astronomy.cs) is pinned by hash. The standalone clock calculates the moon once per minute. Hands and counter follow the current local wall time each second.

Install.ps1 copies the program for this Windows account, adds the sign-in shortcut and opens it. It refuses to overwrite a different build. To update, exit the old clock and archive its installed executable before installing the new build. Verify-Widget.ps1 checks placement and sends two right-clicks to the installed clock, restoring the initial face.

## Checks on 17 December 2026

The installed copy matched the build by SHA-256. The shortcut opened a 240 × 240 window on primary Display 2 with 16 pixels of clearance above and to the right. A second launch left the same single process running. The sign-in shortcut had no per-user disable flag. The session remained signed in.

Both directions of the face switch responded on button press. Proof.exe verified all 86,400 integer second readings and compared lunar illumination and tilt at 17:07:47 UTC with the gallery. The normalized pixel root mean square error between the two 1,000-pixel gallery references and the corresponding native renders was below 0.005 on each clock.
