const incomeForm = document.querySelector('#income-form');
const incomeAlert = incomeForm.querySelector('.alert-container');
const incomeSubmitButton = document.querySelector('[form="income-form"].sumit-btn');
const incomeCategoryToggle = document.querySelector('.category .dropdown-toggle');
const accountToggle = document.querySelector('.account .dropdown-toggle');
const burgerToggler = document.querySelector('.burger-toggler');
const burgerMenu = document.querySelector('.burger-menu-container');

const formatIncomeAmount = (value) => {
    const amount = Number(value);
    if (!Number.isFinite(amount)) {
        throw new Error('The server returned an invalid budget amount. Refresh the page and try again.');
    }

    return amount.toLocaleString(undefined, {
        minimumFractionDigits: 2,
        maximumFractionDigits: 2
    });
};

const updateIncomeBudget = (value) => {
    const formatted = `${formatIncomeAmount(value)} MMK`;
    document.querySelectorAll('.init-budget, .budget-nav-mobile').forEach((element) => {
        element.textContent = formatted;
    });
};

const setIncomeMessage = (message, success) => {
    incomeAlert.textContent = message;
    incomeAlert.className = success
        ? 'alert-container alert alert-success'
        : 'alert-container alert alert-danger';
};

document.querySelectorAll('.category .dropdown-item, .account .dropdown-item').forEach((item) => {
    item.addEventListener('click', (event) => {
        event.preventDefault();
        const group = item.closest('.category, .account');
        const value = item.textContent.trim();
        group.querySelector('.dropdown-toggle').textContent = value;
        const hiddenInput = document.querySelector(
            group.classList.contains('category') ? '.category-value' : '.account-value'
        );
        hiddenInput.value = value;
    });
});

incomeForm.addEventListener('submit', async (event) => {
    event.preventDefault();
    incomeSubmitButton.disabled = true;
    incomeAlert.textContent = '';

    try {
        const response = await fetch(incomeForm.action, {
            method: 'POST',
            body: new FormData(incomeForm),
            headers: { 'X-Requested-With': 'XMLHttpRequest' }
        });
        if (!(response.headers.get('content-type') || '').includes('application/json')) {
            throw new Error('The server returned an unexpected response. Check the Django terminal for errors and try again.');
        }

        const data = await response.json();
        if (!response.ok) {
            throw new Error(data.error || 'The income could not be saved.');
        }

        updateIncomeBudget(data.budget_amount);
        incomeForm.reset();
        setIncomeMessage('Income saved. View your income records here.', true);
        const link = document.createElement('a');
        link.className = 'alert-link';
        link.href = incomeForm.dataset.incomeRecordUrl;
        link.textContent = ' View income records.';
        incomeAlert.append(link);
    } catch (error) {
        setIncomeMessage(error.message, false);
    } finally {
        incomeSubmitButton.disabled = false;
    }
});

incomeForm.addEventListener('reset', () => {
    incomeCategoryToggle.textContent = 'Salary';
    accountToggle.textContent = 'Cash';
    incomeAlert.textContent = '';
    incomeAlert.className = 'alert-container';
});

burgerToggler.addEventListener('click', () => {
    burgerMenu.classList.toggle('open');
    burgerToggler.classList.toggle('open');
});

document.querySelectorAll('.menu-item').forEach((item) => {
    item.addEventListener('click', () => burgerMenu.classList.remove('open'));
});
