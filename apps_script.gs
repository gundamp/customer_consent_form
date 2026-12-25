/**
 * ID photo uploader for the customer consent form (Streamlit app).
 *
 * Paste this into a new project at https://script.google.com while signed in
 * to the Google account whose Drive should hold the photos.
 *
 * Set two Script Properties (Project Settings > Script Properties):
 *   FOLDER_ID     = the ID of the Drive folder to save photos in
 *   UPLOAD_SECRET = a long random password (same as `secret` in Streamlit secrets)
 *
 * Deploy > New deployment > Web app
 *   Execute as: Me
 *   Who has access: Anyone
 * and put the Web app URL in Streamlit secrets as `script_url`.
 */

function doPost(e) {
  try {
    var props = PropertiesService.getScriptProperties();
    var body = JSON.parse(e.postData.contents);

    if (!body.secret || body.secret !== props.getProperty('UPLOAD_SECRET')) {
      return json_({ ok: false, error: 'Not authorised' });
    }

    var bytes = Utilities.base64Decode(body.data);
    var blob = Utilities.newBlob(bytes, body.mimeType || 'application/octet-stream', body.filename || 'id-photo');
    var folder = DriveApp.getFolderById(props.getProperty('FOLDER_ID'));
    var file = folder.createFile(blob);

    return json_({ ok: true, url: file.getUrl(), id: file.getId() });
  } catch (err) {
    return json_({ ok: false, error: String(err) });
  }
}

// Run this once from the editor (select "authorize" > Run) to grant Drive access.
function authorize() {
  var folderId = PropertiesService.getScriptProperties().getProperty('FOLDER_ID');
  Logger.log('Folder OK: ' + DriveApp.getFolderById(folderId).getName());
}

function json_(obj) {
  return ContentService.createTextOutput(JSON.stringify(obj))
    .setMimeType(ContentService.MimeType.JSON);
}
