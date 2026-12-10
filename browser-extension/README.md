# ApplyPilot Form Assistant

This local Chrome/Edge Manifest V3 extension fills recognizable, blank application form fields from a packet you reviewed in ApplyPilot. It uses only the active tab permission, does not upload packet data, avoids sensitive/unknown fields, and never submits a form.

## Install locally

1. Open `chrome://extensions` in Chrome or `edge://extensions` in Edge.
2. Turn on **Developer mode**.
3. Choose **Load unpacked** and select this `browser-extension/` folder.
4. In ApplyPilot, open an approved application packet and choose **Copy browser assistant packet**.
5. Open the employer's application page. Select the extension, choose **Paste copied packet**, inspect the JSON, then choose **Fill current page**.
6. Review every populated field and submit on the employer's site yourself.

The extension fills only recognized empty text, email, phone, URL, textarea, and select controls. Existing values remain untouched. Sensitive, unknown, file-upload, password, checkbox, and demographic controls are skipped. It does not bypass CAPTCHA, login, or site protections.

Remove the extension from the browser's extensions page when no longer needed. This source folder is not published to an extension store.
