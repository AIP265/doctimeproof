const form = document.getElementById('form');
const loading = document.getElementById('loading');
const failed = document.getElementById('failed');
const success = document.getElementById('success');

form.onsubmit = function (event) {
    event.preventDefault();
    event.stopPropagation();

    if (!form.checkValidity()) {
        form.classList.add('was-validated');
        return;
    }

    const fd = new FormData(form);

    fetch('/api/v1/check', {
        method: 'POST',
        body: fd,
    }).then((response) => response.json()).then((resp) => {
        loading.classList.add('d-none');
        document.querySelectorAll('.hash').forEach((e) => {
            e.innerText = resp.hash;
        });
        if (resp.unique) {
            success.classList.remove('d-none');
        } else if (!resp.unique) {
            document.getElementById('fid').innerText = resp.result.id;
            document.getElementById('timestamp').innerText = new Date(resp.result.uploaded * 1000).toLocaleString();
            if (resp.result.author && resp.result.dob) {
                document.getElementById('author').innerText = `${resp.result.author} (${new Date(resp.result.dob).toLocaleDateString()})`;
            } else {
                document.getElementById('author').innerText = '-';
            }
            failed.classList.remove('d-none');
        }
    });
    window.onbeforeunload = function (event) {return false;};
    form.classList.add('d-none');
    loading.classList.remove('d-none');
};
