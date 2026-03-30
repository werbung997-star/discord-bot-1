/**
 * Live Discord Embed Preview
 * Reads from the active embed builder and renders a Discord-styled preview.
 */

const PLACEHOLDERS_DEMO = {
  '{user}': 'MaxMustermann#0001',
  '{user.mention}': '@MaxMustermann',
  '{user.name}': 'MaxMustermann',
  '{server}': 'Mein Server',
  '{server.name}': 'Mein Server',
  '{memberCount}': '1.234',
  '{server.memberCount}': '1.234',
  '{date}': new Date().toLocaleDateString('de-DE'),
  '{time}': new Date().toLocaleTimeString('de-DE', {hour:'2-digit', minute:'2-digit'}),
};

function resolvePlaceholders(text) {
  if (!text) return '';
  let out = text;
  for (const [key, val] of Object.entries(PLACEHOLDERS_DEMO)) {
    out = out.replaceAll(key, val);
  }
  return out;
}

function updatePreview() {
  const activeEvents = ['join', 'leave', 'boost'];
  let activeEvent = null;

  for (const ev of activeEvents) {
    const chk = document.getElementById(`${ev}_enabled`);
    if (chk && chk.checked) { activeEvent = ev; break; }
  }

  if (!activeEvent) activeEvent = 'join';

  const messageRaw = document.getElementById(`${activeEvent}_message`)?.value || '';
  const embedTitle = document.getElementById(`${activeEvent}_embed_title`)?.value || '';
  const embedDesc = document.getElementById(`${activeEvent}_embed_description`)?.value || '';
  const embedAuthor = document.getElementById(`${activeEvent}_embed_author_name`)?.value || '';
  const embedFooter = document.getElementById(`${activeEvent}_embed_footer_text`)?.value || '';
  const embedColor = document.getElementById(`${activeEvent}_embed_color`)?.value || '#5865F2';

  const hasMessage = messageRaw.trim().length > 0;
  const hasEmbed = embedTitle || embedDesc || embedAuthor || embedFooter;

  const previewText = document.getElementById('embed-preview-text');
  const previewEmbed = document.getElementById('embed-preview');
  const previewEmpty = document.getElementById('embed-preview-empty');
  const previewColorBar = document.getElementById('embed-color-bar');
  const previewTitle = document.getElementById('embed-preview-title');
  const previewDesc = document.getElementById('embed-preview-desc');
  const previewAuthor = document.getElementById('embed-preview-author');
  const previewFooter = document.getElementById('embed-preview-footer');

  if (!hasMessage && !hasEmbed) {
    previewText?.classList.add('hidden');
    previewEmbed?.classList.add('hidden');
    previewEmpty?.classList.remove('hidden');
    return;
  }

  previewEmpty?.classList.add('hidden');

  if (hasMessage) {
    previewText.textContent = resolvePlaceholders(messageRaw);
    previewText.classList.remove('hidden');
  } else {
    previewText?.classList.add('hidden');
  }

  if (hasEmbed) {
    previewEmbed.classList.remove('hidden');
    previewColorBar.style.background = embedColor;

    if (embedAuthor) {
      previewAuthor.textContent = resolvePlaceholders(embedAuthor);
      previewAuthor.classList.remove('hidden');
    } else previewAuthor.classList.add('hidden');

    if (embedTitle) {
      previewTitle.textContent = resolvePlaceholders(embedTitle);
      previewTitle.classList.remove('hidden');
    } else previewTitle.classList.add('hidden');

    if (embedDesc) {
      previewDesc.textContent = resolvePlaceholders(embedDesc);
      previewDesc.classList.remove('hidden');
    } else previewDesc.classList.add('hidden');

    if (embedFooter) {
      previewFooter.textContent = resolvePlaceholders(embedFooter);
      previewFooter.classList.remove('hidden');
    } else previewFooter.classList.add('hidden');
  } else {
    previewEmbed?.classList.add('hidden');
  }
}

window.updatePreview = updatePreview;
