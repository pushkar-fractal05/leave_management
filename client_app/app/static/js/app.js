(function ($) {
  const csrf = $('meta[name="csrf-token"]').attr('content');
  $.ajaxSetup({ headers: { 'X-CSRFToken': csrf } });
  function showMessage(message, isError) {
    const node = $('<div>').addClass('toast-message').text(message);
    if (isError) node.css('background', '#9b1c1c');
    $('#toastArea').append(node);
    setTimeout(() => node.fadeOut(300, () => node.remove()), 3500);
  }
  function apiError(xhr) {
    return (xhr.responseJSON && xhr.responseJSON.error) || 'Something went wrong. Please try again.';
  }
  function loadLeaves() {
    $('#loadingLabel').text('Loading...');
    const params = $('#statusFilter').length && $('#statusFilter').val() ? { status: $('#statusFilter').val() } : {};
    $.getJSON('/client-api/leaves', params).done(function (data) {
      const rows = $('#leaveRows').empty();
      $('#pendingCount').text(data.items.filter(x => x.status === 'Pending').length);
      $('#approvedCount').text(data.items.filter(x => x.status === 'Approved').length);
      $('#rejectedCount').text(data.items.filter(x => x.status === 'Rejected').length);
      if (!data.items.length) { rows.append($('<tr>').append($('<td colspan="7">').addClass('text-secondary').text('No leave requests found.'))); }
      data.items.forEach(function (item) {
        const tr = $('<tr>');
        if (item.employee_name) tr.append($('<td>').text(item.employee_name));
        tr.append($('<td>').text(item.leave_type));
        tr.append($('<td>').text(item.start_date + ' → ' + item.end_date));
        tr.append($('<td>').text(item.reason));
        tr.append($('<td>').append($('<span>').addClass('badge rounded-pill ' + (item.status === 'Approved' ? 'text-bg-success' : item.status === 'Rejected' ? 'text-bg-danger' : 'text-bg-warning')).text(item.status)));
        tr.append($('<td>').text(item.admin_comment || '—'));
        const actions = $('<td>');
        if (window.USER_ROLE === 'Admin' && item.status === 'Pending') {
          $('<button>').addClass('btn btn-sm btn-success me-1').text('Approve').on('click', () => decide(item.id, 'Approved')).appendTo(actions);
          $('<button>').addClass('btn btn-sm btn-outline-danger').text('Reject').on('click', () => decide(item.id, 'Rejected')).appendTo(actions);
        } else if (window.USER_ROLE === 'Employee' && item.status === 'Pending') {
          $('<button>').addClass('btn btn-sm btn-outline-primary me-1').text('Edit reason').on('click', () => editLeave(item)).appendTo(actions);
          $('<button>').addClass('btn btn-sm btn-outline-danger').text('Cancel').on('click', () => cancelLeave(item.id)).appendTo(actions);
        } else { actions.text('—'); }
        tr.append(actions); rows.append(tr);
      });
      $('#loadingLabel').text(data.source === 'cache' ? 'Cached result' : '');
    }).fail(xhr => { $('#loadingLabel').text(''); showMessage(apiError(xhr), true); });
  }
  function decide(id, status) {
    const comment = window.prompt('Optional admin comment:') || '';
    $.ajax({ url: '/client-api/leaves/' + id + '/decision', method: 'PATCH', contentType: 'application/json', data: JSON.stringify({ status, admin_comment: comment }) })
      .done(() => { showMessage('Request ' + status.toLowerCase() + '.'); loadLeaves(); })
      .fail(xhr => showMessage(apiError(xhr), true));
  }
  function editLeave(item) {
    const reason = window.prompt('Update the reason for this leave request:', item.reason);
    if (reason === null || !reason.trim()) return;
    $.ajax({ url: '/client-api/leaves/' + item.id, method: 'PATCH', contentType: 'application/json', data: JSON.stringify({ reason: reason.trim() }) })
      .done(() => { showMessage('Request updated.'); loadLeaves(); })
      .fail(xhr => showMessage(apiError(xhr), true));
  }
  function cancelLeave(id) {
    if (!window.confirm('Cancel this pending request?')) return;
    $.ajax({ url: '/client-api/leaves/' + id, method: 'DELETE' }).done(() => { showMessage('Request cancelled.'); loadLeaves(); }).fail(xhr => showMessage(apiError(xhr), true));
  }
  $('#loginForm').on('submit', function (event) {
    event.preventDefault(); const button = $(this).find('button[type="submit"]'); button.prop('disabled', true).text('Signing in...');
    $.ajax({ url: '/login', method: 'POST', contentType: 'application/json', data: JSON.stringify({ email: $('#email').val(), password: $('#password').val() }) })
      .done(() => { window.location.href = '/dashboard'; })
      .fail(xhr => $('#loginMessage').text(apiError(xhr)).addClass('text-danger'))
      .always(() => button.prop('disabled', false).text('Sign in'));
  });
  $('#leaveForm').on('submit', function (event) {
    event.preventDefault(); const button = $(this).find('button[type="submit"]'); button.prop('disabled', true).text('Submitting...');
    const payload = { leave_type: $('#leaveType').val(), start_date: $('#startDate').val(), end_date: $('#endDate').val(), reason: $('#reason').val() };
    $.ajax({ url: '/client-api/leaves', method: 'POST', contentType: 'application/json', data: JSON.stringify(payload) })
      .done(() => { this.reset(); showMessage('Leave request submitted.'); loadLeaves(); })
      .fail(xhr => showMessage(apiError(xhr), true))
      .always(() => button.prop('disabled', false).text('Submit request'));
  });
  $('#refreshButton, #statusFilter').on('click change', loadLeaves);
  $('#logoutButton').on('click', function () { $.post('/logout').done(() => { window.location.href = '/login'; }); });
  if ($('#leaveRows').length) { window.USER_ROLE = document.body.dataset.role || ''; loadLeaves(); }
})(jQuery);
