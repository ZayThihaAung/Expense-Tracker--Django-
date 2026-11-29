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
    new Chart(canvas, {
        type: 'bar',
        data: {
            labels: expenses.map((item) => item.name),
            datasets: [{
                label: 'Expense amount (MMK)',
                data: expenses.map((item) => Number(item.amount)),
                backgroundColor: expenses.map((item) =>
                    Number(item.amount) > 20000 ? 'rgba(255, 99, 132, 0.2)' : 'rgba(0, 123, 255, 0.2)'
                ),
                borderColor: expenses.map((item) =>
                    Number(item.amount) > 20000 ? 'rgba(255, 99, 132, 1)' : 'rgba(0, 123, 255, 1)'
                ),
                borderWidth: 1
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            title: {
                display: true,
                text: 'Expense amounts'
            }
        }
    });
} else {
    canvas.parentElement.style.display = 'none';
}
