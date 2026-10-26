const form = document.getElementById('form');
const loading = document.getElementById('loading');
const failed = document.getElementById('failed');
const failed_msg = document.getElementById('failed-msg');
const success = document.getElementById('success');
const pdf_btn = document.getElementById('pdf-btn');
const esig_btn = document.getElementById('esig-btn');

form.onsubmit = function (event) {
    event.preventDefault();
    event.stopPropagation();

    if (!form.checkValidity()) {
        form.classList.add('was-validated');
        return;
    }

    const fd = new FormData(form);

    const response = fetch('/api/v1/register', {
        method: 'POST',
        body: fd,
    }).then((response) => response.json()).then((resp) => {
        loading.classList.add('d-none');
        if (resp.status == 'success') {
            const uuid = resp.certificate_id;
            pdf_btn.href = `/api/v1/certificate/${uuid}/pdf`;
            esig_btn.href = `/api/v1/certificate/${uuid}/signature`;
            success.classList.remove('d-none');
        } else if (resp.status == 'failed') {
            failed_msg.innerText = resp.message;
            failed.classList.remove('d-none');
        }
    });
    window.onbeforeunload = function (event) {return false;};
    form.classList.add('d-none');
    loading.classList.remove('d-none');
};
