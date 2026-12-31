const incomeList = document.querySelector('.income-list');
const incomeCanvas = document.querySelector('.income-chart');
const incomes = JSON.parse(document.getElementById('income-data').textContent);
const incomeFilterButtons = document.querySelectorAll('.income-category-filter');
const incomeItems = Array.from(incomeList.querySelectorAll('.income-item'));
const emptyIncomeItem = incomeList.querySelector('.income-empty-item');
const emptyIncomeFilterMessage = document.createElement('li');
emptyIncomeFilterMessage.className = 'list-group-item income-empty-item';
emptyIncomeFilterMessage.textContent = 'No income in this category.';
emptyIncomeFilterMessage.hidden = true;
incomeList.append(emptyIncomeFilterMessage);

incomeFilterButtons.forEach((button) => {
    button.addEventListener('click', () => {
        const selectedCategory = button.dataset.category;
        let visibleCount = 0;

        incomeItems.forEach((item) => {
            const matches = selectedCategory === 'all' || item.dataset.category === selectedCategory;
            item.hidden = !matches;
            if (matches) {
                visibleCount += 1;
            }
        });

        if (emptyIncomeItem) {
            emptyIncomeItem.hidden = selectedCategory !== 'all';
        }
        emptyIncomeFilterMessage.hidden = selectedCategory === 'all' || visibleCount > 0;
        incomeFilterButtons.forEach((filterButton) => {
            const isActive = filterButton === button;
            filterButton.classList.toggle('active', isActive);
            filterButton.setAttribute('aria-pressed', String(isActive));
        });
    });
});

let pendingIncomeDeleteForm = null;
const incomeDeleteModalElement = document.querySelector('#income-delete-modal');
const incomeDeleteModal = bootstrap.Modal.getOrCreateInstance(incomeDeleteModalElement);
const incomeDeleteMessage = incomeDeleteModalElement.querySelector('.income-delete-message');
const confirmIncomeDeleteButton = incomeDeleteModalElement.querySelector('.confirm-income-delete');

document.querySelectorAll('.delete-income-form, .delete-all-income-form').forEach((form) => {
    form.addEventListener('submit', (event) => {
        event.preventDefault();
        pendingIncomeDeleteForm = form;

        if (form.classList.contains('delete-all-income-form')) {
            const total = incomes.reduce((sum, income) => sum + Number(income.amount), 0);
            incomeDeleteMessage.textContent =
                `Delete all ${incomes.length} income records totaling ${total.toLocaleString()} MMK? This amount will be subtracted from your budget.`;
        } else {
            const amount = Number(form.dataset.deleteAmount);
            incomeDeleteMessage.textContent =
                `Delete this income record (${amount.toLocaleString()} MMK)? This amount will be subtracted from your budget.`;
        }
        incomeDeleteModal.show();
    });
});

confirmIncomeDeleteButton.addEventListener('click', () => {
    if (pendingIncomeDeleteForm) {
        pendingIncomeDeleteForm.submit();
    }
});

if (incomes.length) {
    const categoryTotals = new Map();
    incomes.forEach((income) => {
        categoryTotals.set(
            income.category,
            (categoryTotals.get(income.category) || 0) + Number(income.amount)
        );
    });
    const categories = Array.from(categoryTotals.entries())
        .sort((first, second) => second[1] - first[1]);
    const categoryColors = {
        Salary: { background: '#D5F2E8', border: '#176B59' },
        Freelance: { background: '#DCE9FF', border: '#2056A3' },
        Business: { background: '#EADCF8', border: '#6A3A91' },
        Investment: { background: '#FFE0B2', border: '#9A4D00' },
        Gift: { background: '#F8DDE5', border: '#8A3D57' },
        Other: { background: '#E8E8E8', border: '#555555' }
    };

    new Chart(incomeCanvas, {
        type: 'horizontalBar',
        data: {
            labels: categories.map(([category]) => category),
            datasets: [{
                label: 'Income by category (MMK)',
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
                text: 'Income by category'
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
    incomeCanvas.parentElement.style.display = 'none';
}
