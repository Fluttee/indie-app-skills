---
name: wordpress-plugin-secret-files
description: Keep private keys and credential files that admins upload to a WordPress plugin (Firebase service account JSON, Apple Sign In .p8, other API key files) out of the public uploads folder. Covers why wp-content/uploads is always downloadable, why .htaccess is not a fix on nginx, storing the key in a non-autoloaded option, and a safe migration that moves existing files without breaking live sites. Use when a plugin accepts a key or certificate file upload, or when a report says uploaded key files can be downloaded.
---

# WordPress plugin: secret files out of uploads

Checked 2026-11-25 on a plugin that supports PHP 7.4 to 8.4. The migration in section 4 was verified on a live WordPress 7.1.5 site: both key URLs went from 200 to 404 after the update and the admin page still found the keys. Behaviour of `wp_upload_bits()` was read from memory, not from WordPress core source: marked below.

## 1. Why uploads is the wrong place

- The web server serves `wp-content/uploads/` as static files. Anyone with the URL downloads a file there, no login needed
- Directory listing may be on, and many key files have guessable names (`AuthKey_<KEYID>.p8`, `<project-id>-firebase-adminsdk-<id>-<hash>.json`)
- `.htaccess` deny rules only work on Apache/LiteSpeed with `AllowOverride`. nginx ignores them. So deny rules plus a random name are defence in depth, not a fix
- Moving files outside the webroot is often impossible on shared hosting

## 2. Store the key in an option

- Read the uploaded temp file, validate it, then `update_option($name, $content, false)`: `false` keeps it out of autoload so it is not loaded on every request
- Read it back with `get_option()` and compare before deleting anything (detects a failed DB write)
- Readers take the content, not a path. Libraries usually accept it directly: `firebase/php-jwt` `JWT::encode($payload, $pemString, 'ES256', ...)`, `google/auth` `ServiceAccountCredentials($scope, $decodedJsonArray)`
- Show only the file name in the admin page, never a download link
- Trade-off: the key is in DB backups and option exports, like any API key setting. Encrypting with a key from `wp_salt()` loses every key if the salts change, so weigh that before adding it

## 3. Validate the upload

- Do not write `preg_match_all(...)` then `count($matches) == 0`: the matches array always has one group, so the check never fails. Use `preg_match(...) === 1`
- PEM content spans lines: the regex needs the `s` flag (`/-----BEGIN (EC )?PRIVATE KEY-----.+-----END (EC )?PRIVATE KEY-----/s`), otherwise every real key is rejected
- Check `$_FILES[...]['error'] === UPLOAD_ERR_OK` and pass the name through `sanitize_file_name(wp_basename(...))`
- Do not call `wp_upload_bits()` for secrets. Not verified in core: it likely writes another copy to `uploads/YYYY/MM/` (with `-1`, `-2` suffixes on repeat uploads) when the site allows that file type

## 4. Migrate existing sites without breaking them

Run once on `init` with a version flag option (autoloaded, cheap to check):

1. If the option is empty, read the legacy file. If it holds a valid key, save it and verify the save
2. Delete the named legacy file only when the option now holds the key. If the file cannot be read or the save failed, keep it, write `.htaccess` deny and `index.php` into its folder, and retry later (a transient of about an hour) instead of setting the flag
3. Delete every valid key in the plugin's own legacy folder: older replaced keys stay there otherwise and stay public on nginx
4. Delete stray copies elsewhere in uploads only when the name matches `<name>(-N).<ext>` and the content is a real private key, so no unrelated media is touched. Avoid `GLOB_BRACE` (missing on musl/Alpine)
5. Remove the legacy folder when it is empty
6. Until the flag is set, readers fall back to the legacy file without cleanup, so the feature keeps working during the switch
7. On upload: save the new key first, then delete the old files

## 5. Tell the site owners

- A patch does not undo the exposure: keys already uploaded should be revoked and regenerated (Apple key in the developer account, service account key in the cloud IAM console)
- Downgrading the plugin after the migration loses the keys, because the files are gone
