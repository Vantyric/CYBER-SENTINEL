# Install a private workspace · دليل التثبيت

[Arabic walkthrough](USER-GUIDE.ar.md) · [English walkthrough](USER-GUIDE.md) · [Restore](RESTORE-GUIDE.md) · [Troubleshooting](TROUBLESHOOTING.md)

## Get the code

Use the [1.1.0 release](https://github.com/Vantyric/CYBER-SENTINEL/releases/tag/v1.1.0). For a direct download choose **CYBER-SENTINEL-ULTIMATE-SOURCE.zip** and **SHA256SUMS.txt**. Compare the SHA-256 printed by the command below with the named line, then extract the ZIP. GitHub also generates a differently packaged source archive, with a different checksum. Choose the named asset to match this receipt.

```sh
shasum -a 256 CYBER-SENTINEL-ULTIMATE-SOURCE.zip
unzip CYBER-SENTINEL-ULTIMATE-SOURCE.zip
cd CYBER-SENTINEL-1.1.0
```

On Linux use `sha256sum`. In Windows PowerShell use `Get-FileHash .\CYBER-SENTINEL-ULTIMATE-SOURCE.zip -Algorithm SHA256` and Extract All. For Git users the alternative is

```sh
git clone --branch v1.1.0 https://github.com/Vantyric/CYBER-SENTINEL.git
cd CYBER-SENTINEL
```

Choose a writable private folder. Install [uv](https://docs.astral.sh/uv/getting-started/installation/) and [Node.js 24 with npm](https://nodejs.org/en/download). Restart the terminal and check `uv --version`, `node --version` and `npm --version`. uv can obtain Python 3.13 automatically. On the first run allow time for locked public package downloads. Install as your own user. No project account, activation, API key, subscription, hosted database or owner permission is needed.

## macOS Apple Silicon

Open Terminal in the source folder. Use `bash Start.command`. Finder may prompt about downloaded files, so review the script and use the terminal command. The first run synchronizes .venv and runs npm ci and the production build. Use `bash Start.command --install` to repeat just that step after a source change. The helper `bash scripts/mac.sh` remains available for existing SQLite operators.

## macOS Intel

Use the same terminal instructions and native x86-64 Python 3.13 and Node 24. An Intel machine was unavailable for this release. Check wheel availability and run the [developer checks](DEVELOPER-GUIDE.md) before using data.

## Linux

In a private directory with Bash, use `bash Start.command`. An Ubuntu CI run exercises the Python and browser stacks. A minimal distribution may need its normal platform build tools or compatible native wheels. No system service is created.

## Windows x64

Use a private, non-synced user directory and a UTF-8 terminal. Run `.\Start.cmd` from PowerShell, or `.\Start.cmd --install` for installation only. Use a short folder name if path limits apply. The local file workers require Windows Job Objects. A restrictive parent process may disallow nested jobs. In that case use a compatible machine. Check the actual [Windows job](https://github.com/Vantyric/CYBER-SENTINEL/actions/workflows/ci.yml) for tested steps. Native desktop interaction is experimental. Keep private data in a folder accessible only to your OS user.

## WSL2

Use a Linux checkout in the distribution home directory. Install uv, Node and npm inside Linux and run `bash Start.command`. Use the loopback URL from that terminal if your Windows configuration forwards localhost. Do not expose the server to the LAN. No native WSL2 run was available.

## First launch on a new machine

1. Choose a **new folder** outside the checkout. Press Enter for the default under your home directory. Keep a note of the folder. Never choose another person's mounted storage.
2. Choose en or ar and sqlite for a new private local database. For PostgreSQL first provision an empty dedicated local database, then supply DATABASE_URL through your private process environment, with driver postgresql+psycopg, localhost or 127.0.0.1, explicit database and no query string. Re-supply it on restart. The wizard stores a database identity digest, language and engine only. Never commit the URL. Do not reuse a schema or vault.
3. Type an administrator name with letters, numbers, dots, dashes or underscores, up to 64 characters. Enter a unique 15–128 character passphrase twice. Input stays hidden. Choose 2 for the synthetic course or 1 for empty. Never combine real material and training.
4. Wait for readiness and the server startup message. Visit [the local address](http://127.0.0.1:8765) on that computer, or copy the printed URL including the language choice. Open Help or start the six-step tour. Use the same folder to restart. `--data "/path/to/workspace"` selects a folder directly, `--check` checks an existing wizard workspace and `--setup-only` stops after setup.
5. Finish jobs, sign out and press Control+C in the original terminal. Use one process per workspace. For another workspace, stop the first one or use another port and browser profile. Loopback cookies are shared across ports in a browser profile.

## Docker Compose on Linux

Requires Docker with Compose and OpenSSL. Build locally from source. In Bash on a **new** checkout run once

```sh
(umask 077 && set -C && printf 'POSTGRES_PASSWORD=%s\n' "$(openssl rand -hex 32)" > .env)
docker compose up --build --wait
docker compose exec app cyber-sentinel init --username analyst --demo
docker compose exec app cyber-sentinel status
```

Keep the one-time credential private. Omit --demo for empty. Sign in on 127.0.0.1:8765 and change the passphrase in Settings. The CLI init path generates a random credential. Keep the private .env file and both volumes together. Stop with `docker compose stop`, resume with `docker compose start`. Never repeat init on restart. Linux CI uses disposable volumes. Apple Silicon Docker was unavailable.

## Update and uninstall

Finish jobs, stop the application, make a [verified paired snapshot](RESTORE-GUIDE.md) and retain your protected original. Unpack the new source in a separate folder and run the install-only step. Restore to a **new** directory under the matching release and schema. For a restored SQLite snapshot without wizard metadata, use SENTINEL_DATA and `uv run --frozen cyber-sentinel status`, then `uv run --frozen cyber-sentinel serve`. Do not run the wizard to initialize an existing database. Confirm counts, permissions, audit and hashes. Roll back by opening the original with its original code. To uninstall, stop the application and remove only that disposable source folder after checking for private data, changes and backups. Retain external directories until you choose a data disposition. No shared runtime needs removal.

## البدء بالعربية

نزّل حزمة المصدر المسماة أعلاه من الإصدار وطابق بصمتها ثم فكّها، أو استنسخ الوسم. ثبّت uv وNode.js 24. افتح الطرفية في مجلد المصدر وشغّل `bash Start.command` على ماك أو لينكس، أو `.\Start.cmd` على ويندوز. اترك مسار مساحة العمل فارغًا لاختيار المجلد الافتراضي أو أعطِ مسارًا جديدًا خاصًا خارج المصدر. اختر ar ثم sqlite ثم اسم المدير وعبارة مرور خاصة من ١٥ إلى ١٢٨ محرفًا مرتين. اختر 2 للتدريب و1 لمساحة فارغة. افتح الرابط المطبوع على الجهاز نفسه بعد جاهزية الخادم. تعرّف على الواجهة عبر [دليل المستخدم](USER-GUIDE.ar.md).

للإيقاف انتظر اكتمال الاستيراد ثم سجّل الخروج واضغط Control+C في الطرفية. في المرة التالية اختر المجلد نفسه. لا تعِد التهيئة. إذا كان المنفذ مستخدمًا شغّل `bash Start.command --port 8790`. احتفظ بالمجلد الأصلي ونسخة احتياطية منفصلة قبل التحديث. لا تحذف بياناتك أو مفاتيحك عند إزالة نسخة البرنامج.
