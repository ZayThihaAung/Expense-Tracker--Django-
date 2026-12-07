const expenseForm = document.querySelector('.expense-form');
const budgetForm = document.querySelector('.budget-form');
const budgetContainer = document.querySelector('.form-budget-container');
const alertContainer = document.querySelector('.alert-container');
const burgerToggler = document.querySelector('.burger-toggler');
const burgerMenu = document.querySelector('.burger-menu-container');
const paymentToggle = document.querySelector('.payment .dropdown-toggle');
const categoryToggle = document.querySelector('.category .dropdown-toggle');

const formatAmount = (value) => {
    const amount = Number(value);
    if (!Number.isFinite(amount)) {
        throw new Error('The server returned an invalid budget amount. Refresh the page and try again.');
    }

    return amount.toLocaleString(undefined, {
        minimumFractionDigits: 2,
        maximumFractionDigits: 2
    });
};

const showMessage = (container, message, success = false) => {
    container.textContent = message;
    container.className = success
        ? 'alert-container alert alert-success'
        : 'alert-container alert alert-danger';
};

const submitForm = async (form) => {
    const response = await fetch(form.action, {
        method: 'POST',
        body: new FormData(form),
        headers: { 'X-Requested-With': 'XMLHttpRequest' }
    });
    const data = await response.json();

    if (!response.ok) {
        throw new Error(data.error || 'The request could not be completed.');
    }
    return data;
};

document.querySelectorAll('.edit-init-budget').forEach((link) => {
    link.addEventListener('click', (event) => {
        event.preventDefault();
        budgetContainer.classList.remove('hide');
        budgetContainer.classList.add('show');
    });
});

document.querySelector('.close-budget').addEventListener('click', () => {
    budgetContainer.classList.remove('show');
    budgetContainer.classList.add('hide');
});

budgetForm.addEventListener('keydown', (event) => {
    if (event.key === 'Escape') {
        budgetContainer.classList.remove('show');
        budgetContainer.classList.add('hide');
    }
});

const updateBalanceDisplay = (value) => {
    const formatted = `${formatAmount(value)} MMK`;

    document.querySelectorAll('.init-budget, .budget-nav-mobile').forEach((element) => {
        element.textContent = formatted;
    });
};

budgetForm.addEventListener('submit', async (event) => {
    event.preventDefault();
    const button = budgetForm.querySelector('[type="submit"]');
    button.disabled = true;

    try {
        const data = await submitForm(budgetForm);
        updateBalanceDisplay(data.budget_amount);
        budgetForm.reset();
        budgetForm.querySelector('.budget-alert').textContent = '';
        budgetContainer.classList.remove('show');
        budgetContainer.classList.add('hide');
    } catch (error) {
        const message = budgetForm.querySelector('.budget-alert');
        message.textContent = error.message;
        message.classList.add('text-danger');
    } finally {
        button.disabled = false;
    }
});

const setupDropdown = (containerSelector, toggleElement, inputSelector) => {
    document.querySelectorAll(`${containerSelector} .dropdown-item`).forEach((item) => {
        item.addEventListener('click', (event) => {
            event.preventDefault();
            const value = item.textContent.trim();
            toggleElement.textContent = value;
            document.querySelector(inputSelector).value = value;
        });
    });
};

setupDropdown('.payment', paymentToggle, '.payment-value');
setupDropdown('.category', categoryToggle, '.category-value');

expenseForm.addEventListener('submit', async (event) => {
    event.preventDefault();
    const button = document.querySelector('[form="expense-form"].sumit-btn');
    button.disabled = true;
    alertContainer.textContent = '';

    try {
        const data = await submitForm(expenseForm);
        updateBalanceDisplay(data.budget_amount);
        showMessage(alertContainer, 'Expense saved. View your expense list here.', true);
        const link = document.createElement('a');
        link.className = 'alert-link';
        link.href = expenseForm.dataset.expenseUrl;
        link.textContent = ' View expenses.';
        alertContainer.append(link);
        expenseForm.reset();
        paymentToggle.textContent = 'Cash';
        categoryToggle.textContent = 'Food';
    } catch (error) {
        showMessage(alertContainer, error.message);
    } finally {
        button.disabled = false;
    }
});

document.querySelector('.reset-budget-form').addEventListener('submit', (event) => {
    if (!window.confirm('Reset your budget to 0 MMK? Your saved expenses will not be deleted.')) {
        event.preventDefault();
    }
});

burgerToggler.addEventListener('click', () => {
    burgerMenu.classList.toggle('open');
    burgerToggler.classList.toggle('open');
});

document.querySelectorAll('.menu-item').forEach((item) => {
    item.addEventListener('click', () => burgerMenu.classList.remove('open'));
});
