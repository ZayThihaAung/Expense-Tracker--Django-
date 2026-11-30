const listTag = document.querySelector('.list-group');
const ascendTag = document.querySelector('.ascend');
const descendTag = document.querySelector('.decend');
const canvas = document.querySelector('.expense-chart');
const expenses = JSON.parse(document.getElementById('expense-data').textContent);

const sortExpenses = (ascending) => {
    const items = Array.from(listTag.querySelectorAll('.expense-item'));
    items.sort((first, second) => {
        const difference = Number(first.dataset.amount) - Number(second.dataset.amount);
        return ascending ? difference : -difference;
    });
    items.forEach((item) => listTag.append(item));
};

ascendTag.addEventListener('click', (event) => {
    event.preventDefault();
    sortExpenses(true);
});

descendTag.addEventListener('click', (event) => {
    event.preventDefault();
    sortExpenses(false);
});

document.querySelectorAll('.delete-all-form').forEach((form) => {
    form.addEventListener('submit', (event) => {
        if (!window.confirm('Delete all saved expenses? This cannot be undone.')) {
            event.preventDefault();
        }
    });
});

document.querySelectorAll('.expense-item form').forEach((form) => {
    form.addEventListener('submit', (event) => {
        if (!window.confirm('Delete this expense?')) {
            event.preventDefault();
        }
    });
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
                backgroundColor: categories.map(([, total]) =>
                    total > 20000 ? 'rgba(255, 99, 132, 0.2)' : 'rgba(0, 123, 255, 0.2)'
                ),
                borderColor: categories.map(([, total]) =>
                    total > 20000 ? 'rgba(255, 99, 132, 1)' : 'rgba(0, 123, 255, 1)'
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
