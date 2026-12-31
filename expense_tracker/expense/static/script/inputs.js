const toggleButtons = document.querySelectorAll('.toggle-btn');
const formPanels = document.querySelectorAll('.form-panel');

toggleButtons.forEach((button) => {
    button.addEventListener('click', () => {
        const targetId = button.dataset.target;
        toggleButtons.forEach((item) => item.classList.toggle('active', item === button));
        formPanels.forEach((panel) => panel.classList.toggle('active', panel.id === targetId));
    });
});

document.querySelectorAll('.custom-dropdown').forEach((group) => {
    const button = group.querySelector('.dropdown-toggle');
    const hiddenInput = group.closest('form').querySelector(`.${group.dataset.inputClass}`);

    group.querySelectorAll('.dropdown-item').forEach((item) => {
        item.addEventListener('click', (event) => {
            event.preventDefault();
            const value = item.textContent.trim();
            button.textContent = value;
            hiddenInput.value = value;
        });
    });
});

const formatBudget = (value) => {
    const amount = Number(value);
    if (!Number.isFinite(amount)) {
        throw new Error('The server returned an invalid budget amount. Refresh the page and try again.');
    }

    return `${amount.toLocaleString(undefined, {
        minimumFractionDigits: 2,
        maximumFractionDigits: 2
    })} MMK`;
};

const displayFeedback = (element, message, success) => {
    element.textContent = message;
    element.className = `entry-feedback ${success ? 'success' : 'error'}`;
};

document.querySelectorAll('.async-entry-form').forEach((form) => {
    const feedback = form.querySelector('.entry-feedback');
    const submitButton = form.querySelector('[type="submit"]');
    const resetDropdownLabels = () => {
        form.querySelectorAll('.custom-dropdown').forEach((group) => {
            const hiddenInput = form.querySelector(`.${group.dataset.inputClass}`);
            group.querySelector('.dropdown-toggle').textContent = hiddenInput.defaultValue;
        });
    };

    form.addEventListener('submit', async (event) => {
        event.preventDefault();
        feedback.textContent = '';
        submitButton.disabled = true;

        try {
            const response = await fetch(form.action, {
                method: 'POST',
                body: new FormData(form),
                headers: { 'X-Requested-With': 'XMLHttpRequest' }
            });
            if (!(response.headers.get('content-type') || '').includes('application/json')) {
                throw new Error('The server returned an unexpected response. Check the Django terminal for errors.');
            }

            const data = await response.json();
            if (!response.ok) {
                throw new Error(data.error || 'The request could not be completed.');
            }

            const currentBudget = formatBudget(data.budget_amount);
            document.querySelectorAll('.sidebar-budget').forEach((element) => {
                element.textContent = currentBudget;
            });
            document.querySelectorAll('.inputs-current-budget').forEach((element) => {
                element.textContent = currentBudget;
            });

            const successMessages = {
                budget: 'Funds added to your budget.',
                expense: 'Expense saved.',
                income: 'Income saved.'
            };
            const entryType = form.dataset.entryType;
            const recordUrl = form.dataset.recordUrl;
            form.reset();
            displayFeedback(feedback, successMessages[entryType], true);

            if (recordUrl) {
                const link = document.createElement('a');
                link.href = recordUrl;
                link.className = 'ms-1';
                link.textContent = entryType === 'income'
                    ? 'View income records.'
                    : 'View expense records.';
                feedback.append(link);
            }
        } catch (error) {
            displayFeedback(feedback, error.message, false);
        } finally {
            submitButton.disabled = false;
        }
    });

    form.addEventListener('reset', () => {
        feedback.textContent = '';
        feedback.className = 'entry-feedback';
        window.setTimeout(resetDropdownLabels, 0);
    });
});

document.querySelector('.reset-budget-form')?.addEventListener('submit', (event) => {
    if (!window.confirm('Reset your budget to 0 MMK? Your saved transactions will not be deleted.')) {
        event.preventDefault();
    }
});
