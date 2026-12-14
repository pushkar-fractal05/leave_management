(function ($) {
  const csrf = $('meta[name="csrf-token"]').attr('content');
  $.ajaxSetup({ headers: { 'X-CSRFToken': csrf } });
  $(document).ajaxComplete(function (event, xhr) {
    if (xhr.getResponseHeader('X-Session-Expired') === '1') window.location.replace('/login');
  });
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
      if (!data.items.length) { rows.append($('<tr>').append($('<td>').attr('colspan', $('#leaveRows').closest('table').find('thead th').length).addClass('text-secondary').text('No leave requests found.'))); }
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
  $('#profileForm').on('submit', function (event) {
    event.preventDefault(); const button = $(this).find('button[type="submit"]'); button.prop('disabled', true).text('Saving...');
    const payload = { full_name: $('#profileName').val(), email: $('#profileEmail').val() };
    if ($('#profilePassword').val()) payload.password = $('#profilePassword').val();
    $.ajax({ url: '/client-api/profile', method: 'PATCH', contentType: 'application/json', data: JSON.stringify(payload) })
      .done(data => { $('#profileName').val(data.user.full_name); $('#profileEmail').val(data.user.email); $('#profilePassword').val(''); $('#navIdentity').text(data.user.full_name + ' · ' + data.user.role); $('#profileMessage').text('Profile saved.').removeClass('text-danger').addClass('text-success'); showMessage('Profile saved.'); })
      .fail(xhr => $('#profileMessage').text(apiError(xhr)).removeClass('text-success').addClass('text-danger'))
      .always(() => button.prop('disabled', false).text('Save profile'));
  });
  function loadEmployees() {
    $.getJSON('/client-api/employees').done(function (data) {
      const rows = $('#employeeRows').empty();
      data.items.forEach(employee => {
        const row = $('<tr>');
        row.append($('<td>').text(employee.id), $('<td>').text(employee.full_name), $('<td>').text(employee.email), $('<td>').text(employee.role), $('<td>').text(employee.is_active ? 'Active' : 'Inactive'));
        rows.append(row);
      });
      if (!data.items.length) rows.append($('<tr>').append($('<td colspan="5">').addClass('text-secondary').text('No employees found.')));
    }).fail(xhr => showMessage(apiError(xhr), true));
  }
  $('#employeeForm').on('submit', function (event) {
    event.preventDefault(); const button = $(this).find('button[type="submit"]'); button.prop('disabled', true).text('Creating...');
    const payload = { full_name: $('#employeeName').val(), email: $('#employeeEmail').val(), password: $('#employeePassword').val() };
    $.ajax({ url: '/client-api/employees', method: 'POST', contentType: 'application/json', data: JSON.stringify(payload) })
      .done(() => { this.reset(); showMessage('Employee account created.'); loadEmployees(); })
      .fail(xhr => showMessage(apiError(xhr), true))
      .always(() => button.prop('disabled', false).text('Create employee'));
  });
  if ($('#employeeRows').length) loadEmployees();
  if ($('#leaveRows').length) { window.USER_ROLE = document.body.dataset.role || ''; loadLeaves(); }
})(jQuery);
