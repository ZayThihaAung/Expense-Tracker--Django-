const listTag = document.querySelector('.list-group');
const canvas = document.querySelector('.expense-chart');
const expenses = JSON.parse(document.getElementById('expense-data').textContent);

const filterButtons = document.querySelectorAll('.category-filter');
const expenseItems = Array.from(listTag.querySelectorAll('.expense-item'));
const noExpensesItem = listTag.querySelector('.empty-item');
const emptyFilterMessage = document.createElement('li');
emptyFilterMessage.className = 'list-group-item empty-item';
emptyFilterMessage.textContent = 'No expenses in this category.';
emptyFilterMessage.hidden = true;
listTag.append(emptyFilterMessage);

const categoryColors = {
    Food: { background: '#FFE0B2', border: '#9A4D00' },
    Entertainment: { background: '#EADCF8', border: '#6A3A91' },
    Transportation: { background: '#D5F2E8', border: '#176B59' },
    Education: { background: '#DCE9FF', border: '#2056A3' },
    Utilities: { background: '#F8DDE5', border: '#8A3D57' },
    Other: { background: '#E8E8E8', border: '#555555' }
};

filterButtons.forEach((button) => {
    button.addEventListener('click', () => {
        const selectedCategory = button.dataset.category;
        let visibleCount = 0;

        expenseItems.forEach((item) => {
            const matches = selectedCategory === 'all' || item.dataset.category === selectedCategory;
            item.hidden = !matches;
            if (matches) {
                visibleCount += 1;
            }
        });

        if (noExpensesItem) {
            noExpensesItem.hidden = selectedCategory !== 'all';
        }
        emptyFilterMessage.hidden = selectedCategory === 'all' || visibleCount > 0;
        filterButtons.forEach((filterButton) => {
            const isActive = filterButton === button;
            filterButton.classList.toggle('active', isActive);
            filterButton.setAttribute('aria-pressed', String(isActive));
        });
    });
});

const deleteModalElement = document.querySelector('#delete-confirmation-modal');
const deleteModal = bootstrap.Modal.getOrCreateInstance(deleteModalElement);
const deleteConfirmationMessage = deleteModalElement.querySelector('.delete-confirmation-message');
const confirmDeleteButton = deleteModalElement.querySelector('.confirm-delete-button');
let pendingDeleteForm = null;

document.querySelectorAll('.delete-expense-form, .delete-all-form').forEach((form) => {
    form.addEventListener('submit', (event) => {
        event.preventDefault();
        pendingDeleteForm = form;
        deleteModalElement.querySelector('#refund-budget-no').checked = true;

        if (form.classList.contains('delete-all-form')) {
            const total = expenses.reduce((sum, expense) => sum + Number(expense.amount), 0);
            deleteConfirmationMessage.textContent =
                `Delete all ${expenses.length} expenses totaling ${total.toLocaleString()} MMK?`;
        } else {
            const amount = Number(form.dataset.deleteAmount);
            deleteConfirmationMessage.textContent =
                `Delete this expense (${amount.toLocaleString()} MMK)?`;
        }

        deleteModal.show();
    });
});

confirmDeleteButton.addEventListener('click', () => {
    if (!pendingDeleteForm) {
        return;
    }

    const refundChoice = deleteModalElement.querySelector('input[name="refund-choice"]:checked');
    if (!refundChoice) {
        return;
    }

    pendingDeleteForm.querySelector('input[name="refund_budget"]').value = refundChoice.value;
    pendingDeleteForm.submit();
});

if (expenses.length) {
    const categoryTotals = new Map();
    expenses.forEach((expense) => {
        const category = expense.category || 'Other';
        categoryTotals.set(category, (categoryTotals.get(category) || 0) + Number(expense.amount));
    });
    const categories = Array.from(categoryTotals.entries())
        .sort((first, second) => second[1] - first[1]);

    new Chart(canvas, {
        type: 'horizontalBar',
        data: {
            labels: categories.map(([category]) => category),
            datasets: [{
                label: 'Total spent by category (MMK)',
                data: categories.map(([, total]) => total),
                backgroundColor: categories.map(([category]) =>
                    (categoryColors[category] || categoryColors.Other).background
                ),
                borderColor: categories.map(([category]) =>
                    (categoryColors[category] || categoryColors.Other).border
                ),
                borderWidth: 1
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            title: {
                display: true,
                text: 'Spending by category'
            },
            scales: {
                xAxes: [{
                    ticks: {
                        beginAtZero: true
                    }
                }]
            }
        }
    });
} else {
    canvas.parentElement.style.display = 'none';
}
