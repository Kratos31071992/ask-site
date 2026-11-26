const burger = document.getElementById('burger');
const nav = document.getElementById('main-nav');

if (burger && nav) {
  burger.addEventListener('click', () => {
    const open = nav.classList.toggle('open');
    burger.setAttribute('aria-expanded', String(open));
  });

  nav.querySelectorAll('a').forEach((link) => {
    link.addEventListener('click', () => {
      nav.classList.remove('open');
      burger.setAttribute('aria-expanded', 'false');
    });
  });
}

const yearEl = document.getElementById('year');
if (yearEl) yearEl.textContent = new Date().getFullYear();

const form = document.getElementById('lead-form');
const statusEl = document.getElementById('form-status');

if (form && statusEl) {
  form.addEventListener('submit', async (event) => {
    event.preventDefault();
    statusEl.className = 'form-status';
    statusEl.textContent = '';

    if (!form.reportValidity()) return;

    const data = {
      name: form.elements.name.value.trim(),
      contact: form.elements.contact.value.trim(),
      message: form.elements.message.value.trim(),
      company: form.elements.company.value,
    };

    const button = form.querySelector('button[type="submit"]');
    button.disabled = true;
    button.textContent = 'Отправляем…';

    try {
      const response = await fetch('/api/request', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(data),
      });
      const result = await response.json().catch(() => ({}));

      if (response.ok && result.ok) {
        form.reset();
        statusEl.classList.add('ok');
        statusEl.textContent = 'Заявка отправлена. Мы свяжемся с вами в ближайшее время.';
      } else {
        const subject = encodeURIComponent('Заявка с сайта АСК');
        const body = encodeURIComponent(
          `Имя: ${data.name}\nКонтакт: ${data.contact}\n\n${data.message}`
        );
        statusEl.classList.add('error');
        statusEl.innerHTML =
          'Не удалось отправить заявку через сайт. ' +
          `<a href="mailto:ask-nnov@yandex.ru?subject=${subject}&body=${body}">` +
          'Отправьте её на ask-nnov@yandex.ru</a> или позвоните: ' +
          '<a href="tel:+79063640311">+7 (906) 364-03-11</a>.';
      }
    } catch (error) {
      statusEl.classList.add('error');
      statusEl.textContent =
        'Нет соединения с сервером. Позвоните нам: +7 (906) 364-03-11 или напишите на ask-nnov@yandex.ru.';
    } finally {
      button.disabled = false;
      button.textContent = 'Отправить заявку';
    }
  });
}
