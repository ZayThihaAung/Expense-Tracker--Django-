const comparisonData = JSON.parse(document.querySelector('#comparison-data').textContent);
const comparisonCanvas = document.querySelector('#comparisonChart');

new Chart(comparisonCanvas, {
    type: 'bar',
    data: {
        labels: ['Income', 'Expenses'],
        datasets: [{
            label: 'Total (MMK)',
            data: [Number(comparisonData.income), Number(comparisonData.expense)],
            backgroundColor: ['#CDEBDD', '#F6D6D2'],
            borderColor: ['#237A55', '#B7463C'],
            borderWidth: 1,
            borderRadius: 10,
            maxBarThickness: 90
        }]
    },
    options: {
        responsive: true,
        maintainAspectRatio: false,
        plugins: {
            legend: { display: false },
            tooltip: {
                callbacks: {
                    label: (context) => ` ${Number(context.raw).toLocaleString()} MMK`
                }
            }
        },
        scales: {
            y: {
                beginAtZero: true,
                ticks: {
                    callback: (value) => Number(value).toLocaleString()
                }
            }
        }
    }
});