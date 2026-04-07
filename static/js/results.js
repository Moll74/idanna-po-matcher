function approveMatch(resultId) {
  const name = (document.getElementById('approver-name').value || '').trim();
  if (!name) { alert('Please enter your name.'); return; }

  fetch('/api/approve/' + resultId, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ approved_by: name }),
  })
    .then(r => r.json())
    .then(d => {
      if (d.success) {
        document.getElementById('approval-msg').innerHTML =
          '<span class="text-success">Approved. Refreshing...</span>';
        setTimeout(() => location.reload(), 1200);
      }
    });
}

function showRejectForm() {
  document.getElementById('reject-form').style.display = 'block';
}

function rejectMatch(resultId) {
  const name = (document.getElementById('approver-name').value || '').trim();
  const reason = (document.getElementById('reject-reason').value || '').trim();
  if (!name) { alert('Please enter your name.'); return; }

  fetch('/api/reject/' + resultId, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ rejected_by: name, reason: reason }),
  })
    .then(r => r.json())
    .then(d => {
      if (d.success) {
        document.getElementById('approval-msg').innerHTML =
          '<span class="text-error">Rejected. Refreshing...</span>';
        setTimeout(() => location.reload(), 1200);
      }
    });
}
