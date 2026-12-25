# Run Sugar Desktop on a Mac with UTM

Use [UTM](https://mac.getutm.app/) to run Sugar as a desktop session inside an
Ubuntu virtual machine on macOS. If you already have an Ubuntu Desktop VM,
start it and skip to [Install Sugar](#install-sugar).

## Create an Ubuntu VM

1. Choose an Ubuntu 24.04 LTS **Desktop** installer for your Mac. If you are
   unsure which Mac you have, run `uname -m` in macOS Terminal.

   | Mac | Output | Ubuntu image |
   | --- | --- | --- |
   | Apple Silicon | `arm64` | [ARM64 Desktop ISO](https://cdimage.ubuntu.com/ubuntu/releases/noble/release/) |
   | Intel | `x86_64` | [AMD64 Desktop ISO](https://releases.ubuntu.com/24.04/) |

2. In UTM, choose **Create a New Virtual Machine → Virtualize → Linux** and
   select the ISO as the boot image. Use the QEMU backend. Start with 4 virtual
   CPU cores, 4–6 GB of RAM, and a 32 GB virtual disk if your Mac has the
   resources available. Leave networking set to **Shared Network**.
3. Save and start the VM. In the Ubuntu installer, install to the VM's virtual
   disk and create an Ubuntu user. Restart when prompted. If the installer
   starts again, eject the ISO using UTM's **Drives** menu and restart the guest
   to boot from the virtual disk.

See the [UTM Ubuntu guide](https://docs.getutm.app/guides/ubuntu/) for additional
VM settings and boot troubleshooting.

## Install Sugar

Sign in to the Ubuntu desktop. Open Terminal inside the VM with **Ctrl+Alt+T**
and run:

```sh
sudo apt update
sudo apt install sucrose
```

If APT cannot locate `sucrose`, enable Ubuntu's `universe` repository with
`sudo add-apt-repository universe`. Then run the two commands again. See
[Using Sugar on Ubuntu](ubuntu.md#ubuntu-2404-noble-numbat) for package details.

## Start and check Sugar

1. Log out of Ubuntu. On the sign-in screen, select your user and open the
   session gear in the lower-right corner.
2. Select **Sugar** and sign in with your Ubuntu password. Complete the
   first-run prompts if they appear.
3. From Sugar Home, open **Calculate**, enter `2 + 2`, and confirm the result
   is `4`. If Calculate is not a favorite, look for it in the activity list.
4. Stop Calculate and open the **Journal** from Sugar Home. Look for the
   Calculate entry to check that the activity was recorded.
5. To return to Ubuntu, log out of Sugar and select **Ubuntu** from the same
   session menu before signing in again.

If the Sugar Terminal activity fails to launch, use Ubuntu's Terminal from the
Ubuntu desktop session. You can also open a guest text console with
**Ctrl+Alt+F3** and sign in at the console prompt.

### Terminal fails with a `readfp` error

In Ubuntu Terminal, check the latest activity log:

```sh
ls -t ~/.sugar/default/logs/*Terminal*.log | head -1 | xargs -r tail -n 25
```

If the traceback shows `conf.readfp(f)` and an `AttributeError` for `readfp`,
the activity uses a method [removed in Python 3.12](https://docs.python.org/3.12/whatsnew/3.12.html#configparser).
If you already have a personal copy of Terminal, inspect it before making
changes. Otherwise, copy the packaged activity and update the call locally:

```sh
(
  set -e
  activity="$HOME/Activities/Terminal.activity"
  mkdir -p "$HOME/Activities"
  if [ -e "$activity" ]; then
    echo "A personal Terminal copy already exists. Stopping."
    exit 1
  fi
  cp -R /usr/share/sugar/activities/Terminal.activity "$activity"
  sed -i 's/conf\.readfp(f)/conf.read_file(f)/g' "$activity/terminal.py"
  grep -n 'conf.read_file(f)' "$activity/terminal.py"
)
```

Sign back into Sugar, launch Terminal from the activity list, and run
`echo "Terminal works"` to check that the shell responds.

## Develop and test in the VM

Use the [development environment guide](development-environment.md) to choose
between developing a Sugar activity with the Ubuntu packages and building the
Sugar shell from source. If you are testing Jo, the
[Journal reflection integration report](https://github.com/sugarlabs/GSoC/blob/master/archives/2026/student-reports/GSoC_2026_Final_Report_Shubham_Sharma.md#resources)
links to the development revisions for the Journal, Sugar-AI, and Reflection
Engine.
