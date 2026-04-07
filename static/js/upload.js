// Drag-and-drop file upload handling
document.addEventListener('DOMContentLoaded', function () {
  ['po', 'invoice', 'gr'].forEach(docType => {
    const drop = document.getElementById('drop-' + docType);
    const fileInput = document.getElementById('file-' + docType);
    if (!drop || !fileInput) return;

    drop.addEventListener('dragover', e => { e.preventDefault(); drop.classList.add('dragover'); });
    drop.addEventListener('dragleave', () => drop.classList.remove('dragover'));
    drop.addEventListener('drop', e => {
      e.preventDefault();
      drop.classList.remove('dragover');
      const file = e.dataTransfer.files[0];
      if (file) uploadFile(file, docType);
    });

    fileInput.addEventListener('change', () => {
      if (fileInput.files[0]) uploadFile(fileInput.files[0], docType);
    });
  });
});

function uploadFile(file, docType) {
  const statusEl = document.getElementById('status-' + docType);
  const dropEl = document.getElementById('drop-' + docType);

  statusEl.textContent = 'Uploading...';
  statusEl.className = 'upload-status';

  const formData = new FormData();
  formData.append('file', file);

  fetch('/api/upload/' + docType, { method: 'POST', body: formData })
    .then(r => r.json())
    .then(data => {
      if (data.error) {
        statusEl.textContent = 'Error: ' + data.error;
        statusEl.className = 'upload-status error';
        return;
      }

      const label = `${file.name} — PO: ${data.po_number || '?'}, ${data.line_item_count} lines`;
      dropEl.querySelector('.drop-label').textContent = label;
      dropEl.querySelector('.drop-sub').textContent = `Vendor: ${data.vendor_name || '?'} | Total: ${data.grand_total}`;
      dropEl.classList.add('uploaded');

      statusEl.textContent = data.needs_review
        ? 'Uploaded (review suggested — some fields may need manual correction)'
        : 'Uploaded successfully';
      statusEl.className = 'upload-status ' + (data.needs_review ? '' : 'success');

      // Pre-fill PO number if empty
      const poInput = document.getElementById('po-number-input');
      if (poInput && !poInput.value && data.po_number) {
        poInput.value = data.po_number;
      }

      // Show raw text if needs review
      if (data.needs_review && data.raw_text) {
        showRawTextModal(data.raw_text);
      }
    })
    .catch(() => {
      statusEl.textContent = 'Upload failed. Check the file and try again.';
      statusEl.className = 'upload-status error';
    });
}

function runMatch() {
  const poNumber = document.getElementById('po-number-input').value.trim();
  if (!poNumber) {
    setMatchStatus('Please enter a PO number.', 'error');
    return;
  }

  const btn = document.getElementById('run-match-btn');
  btn.disabled = true;
  btn.textContent = 'Running...';
  setMatchStatus('', '');

  fetch('/api/match', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ po_number: poNumber }),
  })
    .then(r => r.json())
    .then(data => {
      btn.disabled = false;
      btn.textContent = 'Run 3-Way Match';
      if (data.error) {
        setMatchStatus('Error: ' + data.error, 'error');
        return;
      }
      window.location.href = '/results/' + data.result_id;
    })
    .catch(() => {
      btn.disabled = false;
      btn.textContent = 'Run 3-Way Match';
      setMatchStatus('Request failed. Is the server running?', 'error');
    });
}

function setMatchStatus(msg, type) {
  const el = document.getElementById('match-status');
  if (!el) return;
  el.textContent = msg;
  el.style.color = type === 'error' ? 'var(--error)' : 'var(--success)';
}

function toggleManual() {
  const el = document.getElementById('manual-entry');
  el.style.display = el.style.display === 'none' ? 'block' : 'none';
  updateManualHeaders();
}

function updateManualHeaders() {
  const type = document.getElementById('manual-type').value;
  const isGr = type === 'gr';
  document.getElementById('manual-qty-header').textContent = isGr ? 'Qty Received' : 'Qty';
  document.getElementById('manual-price-header').style.display = isGr ? 'none' : '';
  document.getElementById('manual-linetotal-header').style.display = isGr ? 'none' : '';
  document.getElementById('manual-total-group').style.display = isGr ? 'none' : '';
}

function addLine() {
  const tbody = document.getElementById('manual-lines-body');
  const rowCount = tbody.rows.length + 1;
  const type = document.getElementById('manual-type').value;
  const isGr = type === 'gr';
  const row = document.createElement('tr');
  row.innerHTML = `
    <td>${rowCount}</td>
    <td><input type="text" class="li-desc" placeholder="Item description"></td>
    <td><input type="number" class="li-qty" step="0.01" value="1"></td>
    ${!isGr ? '<td><input type="number" class="li-price" step="0.01" value="0"></td>' : '<td style="display:none"></td>'}
    ${!isGr ? '<td><input type="number" class="li-total" step="0.01" value="0"></td>' : '<td style="display:none"></td>'}
    <td><button class="btn-danger-sm" onclick="removeLine(this)">x</button></td>
  `;
  tbody.appendChild(row);
}

function removeLine(btn) {
  btn.closest('tr').remove();
}

function submitManual() {
  const type = document.getElementById('manual-type').value;
  const poNumber = document.getElementById('manual-po-number').value.trim();
  const vendor = document.getElementById('manual-vendor').value.trim();
  const total = parseFloat(document.getElementById('manual-total').value) || 0;
  const isGr = type === 'gr';

  const lineItems = [];
  document.querySelectorAll('#manual-lines-body tr').forEach((row, i) => {
    const desc = row.querySelector('.li-desc').value.trim();
    if (!desc) return;
    const qty = parseFloat(row.querySelector('.li-qty').value) || 0;
    if (isGr) {
      lineItems.push({ line_number: i + 1, description: desc, quantity_received: qty });
    } else {
      const price = parseFloat(row.querySelector('.li-price').value) || 0;
      const lineTotal = parseFloat(row.querySelector('.li-total').value) || qty * price;
      lineItems.push({ line_number: i + 1, description: desc, quantity: qty, unit_price: price, line_total: lineTotal });
    }
  });

  const resultEl = document.getElementById('manual-result');
  resultEl.textContent = 'Saving...';

  fetch('/api/upload/manual', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ doc_type: type, po_number: poNumber, vendor_name: vendor, grand_total: total, line_items: lineItems }),
  })
    .then(r => r.json())
    .then(d => {
      resultEl.textContent = d.success ? 'Saved successfully.' : ('Error: ' + d.error);
      resultEl.style.color = d.success ? 'var(--success)' : 'var(--error)';
      if (d.success && !document.getElementById('po-number-input').value) {
        document.getElementById('po-number-input').value = poNumber;
      }
    });
}

function showRawTextModal(text) {
  const msg = 'Some fields could not be automatically extracted from the PDF.\n\nExtracted text:\n\n' + text.slice(0, 800) + '\n\nPlease verify the PO number and vendor name are correct, or use manual entry.';
  alert(msg);
}
