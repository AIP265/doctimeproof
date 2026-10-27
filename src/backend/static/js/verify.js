const form_block = document.getElementById('form');
const form_uuid = document.getElementById('form-uuid');
const uuid_input = document.getElementById('uuid');
const form_esig = document.getElementById('form-esig');
const loading = document.getElementById('loading');
const failed = document.getElementById('failed');
const failed_msg = document.getElementById('failed-msg');
const success_uuid = document.getElementById('success-uuid');
const result_esig = document.getElementById('result-esig');
const esig_success = document.getElementById('esig-success');
const esig_failed = document.getElementById('esig-failed');
const esig_failed_msg = document.getElementById('res-failed-msg');

form_uuid.onsubmit = function (event) {
    event.preventDefault();
    event.stopPropagation();

    if (!form_uuid.checkValidity()) {
        form_uuid.classList.add('was-validated');
        return;
    }

    verifyByUuid(uuid_input.value);
};

const queryString = window.location.search;
const urlParams = new URLSearchParams(queryString);
if (urlParams.get('uuid')) {
    verifyByUuid(urlParams.get('uuid'));
}

function verifyByUuid(uuid) {
    fetch(`/api/v1/certificate/${uuid}`).then((response) => response.json()).then((resp) => {
        loading.classList.add('d-none');
        if (resp.status == 'success') {
            document.getElementById('rid-uuid').innerText = resp.result.uuid;
            document.getElementById('rid-cert-timestamp').innerText = new Date(resp.result.timestamp * 1000);
            document.getElementById('rid-timestamp').innerText = new Date(resp.result.file.timestamp * 1000);
            document.getElementById('rid-hash').innerText = resp.result.file.hash;
            if (resp.result.file.author && resp.result.file.dob) {
                document.getElementById('rid-author').innerText = `${resp.result.file.author} (${new Date(resp.result.file.dob).toLocaleDateString()})`;
            } else {
                document.getElementById('rid-author').innerText = '-';
            }
            success_uuid.classList.remove('d-none');
        } else if (resp.status == 'failed') {
            failed_msg.innerText = resp.message;
            failed.classList.remove('d-none');
        }
    });
    form_block.classList.add('d-none');
    loading.classList.remove('d-none');
}

form_esig.onsubmit = function (event) {
    event.preventDefault();
    event.stopPropagation();

    if (!form_esig.checkValidity()) {
        form_esig.classList.add('was-validated');
        return;
    }


    const fd = new FormData(form_esig);

    fetch(`/api/v1/verify`, { method: 'POST', body: fd }).then((response) => response.json()).then((resp) => {
        loading.classList.add('d-none');
        result_esig.classList.remove('d-none');
        if (resp.status == 'success') {
            esig_success.classList.remove('d-none');
        } else if (resp.status == 'failed') {
            esig_failed_msg.innerText = resp.message;
            esig_failed.classList.remove('d-none');
        }
        document.getElementById('res-subject').innerText = resp.result.subject;
        document.getElementById('res-issuer').innerText = resp.result.issuer;
        document.getElementById('res-serial').innerText = resp.result.serial_number;
        document.getElementById('res-fingerprint').innerText = resp.result.fingerprint;
        document.getElementById('res-valid').innerText = `${new Date(resp.result.issued * 1000).toLocaleString()} – ${new Date(resp.result.expires * 1000).toLocaleString()}`;
    });
    form_block.classList.add('d-none');
    loading.classList.remove('d-none');
};
