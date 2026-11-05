// Login, register and forgot-password popups (Bootstrap 5 modals + fetch)
const navigationEntry = performance.getEntriesByType('navigation')[0];
if (navigationEntry && navigationEntry.type === 'reload') {
  history.scrollRestoration = 'manual';
  window.addEventListener('pageshow', () => {
    window.scrollTo(0, 0);
    history.scrollRestoration = 'auto';
  }, { once: true });
}

document.addEventListener('DOMContentLoaded', () => {
  const loginEl = document.getElementById('loginModal');
  const registerEl = document.getElementById('registerModal');
  const forgotEl = document.getElementById('forgotModal');
  if (!loginEl || !registerEl || !forgotEl) return;   // logged-in users have no popups

  const loginForm = document.getElementById('login-form');
  const registerForm = document.getElementById('register-form');
  const forgotForm = document.getElementById('forgot-form');
  const resetForm = document.getElementById('reset-form');
  const loginAlert = document.getElementById('login-alert');

  const loginModal = bootstrap.Modal.getOrCreateInstance(loginEl);
  const registerModal = bootstrap.Modal.getOrCreateInstance(registerEl);
  const forgotModal = bootstrap.Modal.getOrCreateInstance(forgotEl);
  const params = new URLSearchParams(window.location.search);

  // ---------- helpers ----------
  function clearErrors(form) {
    form.querySelectorAll('[data-error-for]').forEach(el => {
      el.textContent = '';
      if (el.classList.contains('alert')) el.classList.add('d-none');
    });
  }

  function showErrors(form, errors) {
    clearErrors(form);
    for (const [field, messages] of Object.entries(errors)) {
      const el = form.querySelector(`[data-error-for="${field}"]`) ||
                 form.querySelector('[data-error-for="__all__"]');
      if (!el) continue;
      el.textContent = messages.join(' ');
      el.classList.remove('d-none');
    }
  }

  async function postForm(form) {
    const button = form.querySelector('button[type="submit"]');
    button.disabled = true;                      // stop double submit
    try {
      const res = await fetch(form.action, {
        method: 'POST',
        body: new FormData(form),                // includes the CSRF token
        headers: { 'X-Requested-With': 'XMLHttpRequest' },
      });
      return await res.json();
    } catch (err) {
      return { success: false, errors: { __all__: ['Something went wrong. Please try again.'] } };
    } finally {
      button.disabled = false;
    }
  }

  // Bootstrap cannot show two modals at once: hide one, then show the other.
  function switchModal(from, to) {
    from._element.addEventListener('hidden.bs.modal', () => to.show(), { once: true });
    from.hide();
  }

  // Show a green message in the login popup the next time it opens
  function showLoginMessage(text, identifier) {
    loginEl.addEventListener('show.bs.modal', () => {
      loginAlert.textContent = text;
      loginAlert.classList.remove('d-none');
      if (identifier) loginForm.querySelector('[name="identifier"]').value = identifier;
    }, { once: true });
  }

  const modals = { loginModal, registerModal, forgotModal };

  // ---------- links that switch popups (Create an account / Log in / Forgot password) ----------
  document.querySelectorAll('[data-switch-modal]').forEach(link => {
    link.addEventListener('click', e => {
      e.preventDefault();
      const target = modals[link.dataset.switchModal];
      const current = bootstrap.Modal.getInstance(link.closest('.modal'));
      if (target && current) switchModal(current, target);
    });
  });

  // ---------- where to go after login ----------
  loginEl.addEventListener('show.bs.modal', e => {
    const next = (e.relatedTarget && e.relatedTarget.dataset.loginNext) || params.get('next') || '';
    loginForm.querySelector('[name="next"]').value = next;
  });

  // Clean up when popups close
  loginEl.addEventListener('hidden.bs.modal', () => {
    clearErrors(loginForm);
    loginForm.querySelector('[name="password"]').value = '';
    loginAlert.classList.add('d-none');
  });
  registerEl.addEventListener('hidden.bs.modal', () => clearErrors(registerForm));

  // ---------- register ----------
  registerForm.addEventListener('submit', async e => {
    e.preventDefault();
    const data = await postForm(registerForm);
    if (data.success) {
      registerForm.reset();
      loginEl.addEventListener('shown.bs.modal',
        () => loginForm.querySelector('[name="password"]').focus(), { once: true });
      showLoginMessage(data.message, data.email);
      switchModal(registerModal, loginModal);
    } else {
      showErrors(registerForm, data.errors || {});
    }
  });

  // ---------- login ----------
  loginForm.addEventListener('submit', async e => {
    e.preventDefault();
    loginAlert.classList.add('d-none');
    const data = await postForm(loginForm);
    if (data.success) {
      window.location.href = data.redirect || window.location.pathname;
    } else {
      showErrors(loginForm, data.errors || {});
    }
  });

  // ---------- forgot password ----------
  // always start at step 1 when the popup opens
  forgotEl.addEventListener('show.bs.modal', () => {
    forgotForm.classList.remove('d-none');
    resetForm.classList.add('d-none');
    forgotForm.reset();
    resetForm.reset();
    clearErrors(forgotForm);
    clearErrors(resetForm);
  });

  // Step 1: send the code
  forgotForm.addEventListener('submit', async e => {
    e.preventDefault();
    const data = await postForm(forgotForm);
    if (data.success) {
      resetForm.querySelector('[name="identifier"]').value =
        forgotForm.querySelector('[name="identifier"]').value;
      document.getElementById('reset-info').textContent = data.message;
      forgotForm.classList.add('d-none');
      resetForm.classList.remove('d-none');
    } else {
      showErrors(forgotForm, data.errors || {});
    }
  });

  // Step 2: change the password
  resetForm.addEventListener('submit', async e => {
    e.preventDefault();
    const data = await postForm(resetForm);
    if (data.success) {
      showLoginMessage(data.message, '');
      switchModal(forgotModal, loginModal);
    } else {
      showErrors(resetForm, data.errors || {});
    }
  });

  // ---------- open the requested popup automatically ----------
  if (params.get('register') === '1') registerModal.show();
  else if (params.get('login') === '1') loginModal.show();
});
