console.log('Analysis page loaded');

const INRCurrencyFormatter = new Intl.NumberFormat('en-IN', {
    style: 'currency',
    currency: 'INR',
    maximumFractionDigits: 2
});

function formatINR(value) {
    return INRCurrencyFormatter.format(Number(value || 0));
}

Chart.defaults.color = '#a0a0b8';
Chart.defaults.borderColor = '#2d2d44';
Chart.defaults.font.family = "'Segoe UI', Tahoma, Geneva, Verdana, sans-serif";

const colors = {
    primary: '#8b7ff4',
    secondary: '#a996ff',
    danger: '#ff5f6d',
    success: '#2ed573',
    muted: '#a0a0b8',
    gradient: ['#8b7ff4', '#5e72e4', '#2ed573', '#ff6b6b', '#ffa502', '#70a1ff', '#ff8f8f', '#7bed9f']
};

let trendChart;
let categoryChart;
let budgetChart;
let heatmapChart;
let currentPeriod = 'daily';

function initializeCharts() {
    createTrendChart();
    createCategoryChart();
    createBudgetChart();
    createHeatmapChart();
    populateTopCategories();
    calculateStatistics();
    generateInsights();
}

function getCurrentPeriodData() {
    let series = [];
    if (currentPeriod === 'daily') {
        series = analysisData.daily_spending || [];
    } else if (currentPeriod === 'weekly') {
        series = analysisData.weekly_spending || [];
    } else {
        series = analysisData.monthly_spending || [];
    }

    const labels = series.map((item) => {
        if (currentPeriod === 'daily') {
            return new Date(item.date).toLocaleDateString('en-IN', { day: 'numeric', month: 'short' });
        }
        if (currentPeriod === 'weekly') {
            return item.week;
        }
        return item.month;
    });

    return {
        labels,
        values: series.map((item) => Number(item.amount || 0))
    };
}

function drawNoData(canvasId, message) {
    const canvas = document.getElementById(canvasId);
    if (!canvas) {
        return;
    }
    const ctx = canvas.getContext('2d');
    ctx.clearRect(0, 0, canvas.width, canvas.height);
    ctx.fillStyle = colors.muted;
    ctx.font = '14px Segoe UI';
    ctx.textAlign = 'center';
    ctx.fillText(message, canvas.width / 2, canvas.height / 2);
}

function createTrendChart() {
    const canvas = document.getElementById('trendChart');
    if (!canvas) {
        return;
    }

    const data = getCurrentPeriodData();
    if (trendChart) {
        trendChart.destroy();
    }

    if (!data.values.length) {
        drawNoData('trendChart', 'No trend data available yet.');
        return;
    }

    trendChart = new Chart(canvas.getContext('2d'), {
        type: 'line',
        data: {
            labels: data.labels,
            datasets: [{
                label: 'Spending',
                data: data.values,
                borderColor: colors.primary,
                backgroundColor: 'rgba(139, 127, 244, 0.14)',
                borderWidth: 3,
                fill: true,
                tension: 0.35,
                pointRadius: 3,
                pointHoverRadius: 5
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: { display: false },
                tooltip: {
                    backgroundColor: '#252538',
                    borderColor: colors.primary,
                    borderWidth: 1,
                    callbacks: {
                        label: (context) => formatINR(context.parsed.y)
                    }
                }
            },
            scales: {
                y: {
                    beginAtZero: true,
                    ticks: {
                        callback: (value) => formatINR(value)
                    }
                },
                x: {
                    grid: { display: false }
                }
            }
        }
    });
}

function createCategoryChart() {
    const canvas = document.getElementById('categoryChart');
    if (!canvas) {
        return;
    }

    const categories = analysisData.category_breakdown || [];
    if (categoryChart) {
        categoryChart.destroy();
    }

    if (!categories.length) {
        drawNoData('categoryChart', 'No category data available yet.');
        return;
    }

    categoryChart = new Chart(canvas.getContext('2d'), {
        type: 'doughnut',
        data: {
            labels: categories.map((row) => row.category),
            datasets: [{
                data: categories.map((row) => Number(row.amount || 0)),
                backgroundColor: colors.gradient,
                borderWidth: 0,
                hoverOffset: 8
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: {
                    position: 'bottom',
                    labels: { padding: 14 }
                },
                tooltip: {
                    backgroundColor: '#252538',
                    borderColor: colors.primary,
                    borderWidth: 1,
                    callbacks: {
                        label: (context) => {
                            const total = context.dataset.data.reduce((sum, value) => sum + value, 0);
                            const percentage = total > 0 ? ((context.parsed / total) * 100).toFixed(1) : '0.0';
                            return `${context.label}: ${formatINR(context.parsed)} (${percentage}%)`;
                        }
                    }
                }
            }
        }
    });
}

function createBudgetChart() {
    const canvas = document.getElementById('budgetChart');
    if (!canvas) {
        return;
    }

    const budgetRows = analysisData.budget_vs_actual || [];
    if (budgetChart) {
        budgetChart.destroy();
    }

    if (!budgetRows.length) {
        drawNoData('budgetChart', 'No budget allocation data available.');
        return;
    }

    budgetChart = new Chart(canvas.getContext('2d'), {
        type: 'bar',
        data: {
            labels: budgetRows.map((row) => row.category),
            datasets: [
                {
                    label: 'Budget',
                    data: budgetRows.map((row) => Number(row.budget || 0)),
                    backgroundColor: 'rgba(139, 127, 244, 0.35)',
                    borderColor: colors.primary,
                    borderWidth: 1.5
                },
                {
                    label: 'Actual',
                    data: budgetRows.map((row) => Number(row.actual || 0)),
                    backgroundColor: 'rgba(255, 95, 109, 0.32)',
                    borderColor: colors.danger,
                    borderWidth: 1.5
                }
            ]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                tooltip: {
                    callbacks: {
                        label: (context) => `${context.dataset.label}: ${formatINR(context.parsed.y)}`
                    }
                }
            },
            scales: {
                y: {
                    beginAtZero: true,
                    ticks: {
                        callback: (value) => formatINR(value)
                    }
                },
                x: {
                    grid: { display: false }
                }
            }
        }
    });
}

function createHeatmapChart() {
    const canvas = document.getElementById('heatmapChart');
    if (!canvas) {
        return;
    }

    const heatData = analysisData.daily_heatmap || [];
    if (heatmapChart) {
        heatmapChart.destroy();
    }

    if (!heatData.length) {
        drawNoData('heatmapChart', 'No daily intensity data available.');
        return;
    }

    const last14 = heatData.slice(-14);
    const amounts = last14.map((row) => Number(row.amount || 0));
    const maxValue = Math.max(...amounts, 1);

    heatmapChart = new Chart(canvas.getContext('2d'), {
        type: 'bar',
        data: {
            labels: last14.map((row) => {
                const date = new Date(row.date);
                return date.toLocaleDateString('en-IN', { day: '2-digit', month: 'short' });
            }),
            datasets: [{
                label: 'Daily Spend',
                data: amounts,
                backgroundColor: amounts.map((value) => {
                    const intensity = value / maxValue;
                    return `rgba(139, 127, 244, ${Math.max(0.12, intensity).toFixed(2)})`;
                }),
                borderColor: colors.primary,
                borderWidth: 1
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: { display: false },
                tooltip: {
                    callbacks: {
                        label: (context) => formatINR(context.parsed.y)
                    }
                }
            },
            scales: {
                y: {
                    beginAtZero: true,
                    ticks: { callback: (value) => formatINR(value) }
                },
                x: {
                    grid: { display: false }
                }
            }
        }
    });
}

function populateTopCategories() {
    const container = document.getElementById('topCategoriesList');
    if (!container) {
        return;
    }

    const categories = analysisData.top_categories || analysisData.category_breakdown || [];
    if (!categories.length) {
        container.innerHTML = '<p class="empty-state">No top categories available yet.</p>';
        return;
    }

    container.innerHTML = categories.map((row, index) => `
        <div class="category-item">
            <div class="category-meta">
                <h4>${row.category}</h4>
                <p>Rank #${index + 1}</p>
            </div>
            <div class="category-value">${formatINR(row.amount)}</div>
        </div>
    `).join('');
}

function calculateStatistics() {
    const stats = analysisData.stats || {};
    document.getElementById('avgDaily').textContent = formatINR(stats.avg_daily || 0);
    document.getElementById('avgWeekly').textContent = formatINR(stats.avg_weekly || 0);
    document.getElementById('highestCategory').textContent = stats.highest_category || '-';
    document.getElementById('budgetEfficiency').textContent = `${Number(stats.budget_efficiency || 0).toFixed(1)}%`;
}

function generateInsights() {
    const insights = analysisData.insights || {};
    document.getElementById('spendingPattern').textContent = insights.pattern || 'No spending pattern insight yet.';
    document.getElementById('prediction').textContent = insights.prediction || 'Prediction unavailable.';
    document.getElementById('recommendation').textContent = insights.recommendation || 'Recommendation unavailable.';
}

document.querySelectorAll('.period-btn').forEach((button) => {
    button.addEventListener('click', function () {
        document.querySelectorAll('.period-btn').forEach((btn) => btn.classList.remove('active'));
        this.classList.add('active');
        currentPeriod = this.dataset.period;
        createTrendChart();
    });
});

document.addEventListener('DOMContentLoaded', initializeCharts);
