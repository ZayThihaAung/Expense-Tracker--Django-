document.addEventListener('DOMContentLoaded', function () {
    // Open Reset Modal
    document.getElementById('open-reset-modal').addEventListener('click', function () {
        openModal('reset');
    });

    // Open Delete Modal
    document.getElementById('open-delete-modal').addEventListener('click', function () {
        openModal('delete');
    });

    // Step 2: Enable Reset button only when user types "RESET"
    const resetInput = document.getElementById('reset-confirm-input');
    const confirmResetBtn = document.getElementById('confirm-reset-btn');
    resetInput.addEventListener('input', function () {
        confirmResetBtn.disabled = this.value.trim() !== 'RESET';
    });

    // Step 2: Enable Delete button only when user types "DELETE"
    const deleteInput = document.getElementById('delete-confirm-input');
    const confirmDeleteBtn = document.getElementById('confirm-delete-btn');
    deleteInput.addEventListener('input', function () {
        confirmDeleteBtn.disabled = this.value.trim() !== 'DELETE';
    });
});

function openModal(type) {
    document.getElementById(`${type}-step-1`).classList.remove('hide');
    document.getElementById(`${type}-step-2`).classList.add('hide');
    document.getElementById(`${type}-confirm-input`).value = '';
    document.getElementById(`confirm-${type}-btn`).disabled = true;
    document.getElementById(`${type}-modal`).classList.remove('hide');
}

function goToStep2(type) {
    document.getElementById(`${type}-step-1`).classList.add('hide');
    document.getElementById(`${type}-step-2`).classList.remove('hide');
    document.getElementById(`${type}-confirm-input`).focus();
}

function closeModal(modalId) {
    document.getElementById(modalId).classList.add('hide');
}