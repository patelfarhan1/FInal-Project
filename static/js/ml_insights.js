const INR_FORMATTER = new Intl.NumberFormat('en-IN', {
    style: 'currency',
    currency: 'INR',
    maximumFractionDigits: 2
});

function formatINR(value) {
    return INR_FORMATTER.format(Number(value || 0));
}

let forecastChart;
let categoryForecastChart;

document.addEventListener('DOMContentLoaded', () => {
    if (typeof ML_INSIGHTS === 'undefined' || !ML_INSIGHTS) {
        return;
    }

    renderOverview(ML_INSIGHTS.descriptive || {}, ML_INSIGHTS.predictive || {});
    renderForecastChart(ML_INSIGHTS.forecast || [], ML_INSIGHTS.predictive || {});
    renderCategoryForecast(ML_INSIGHTS.predictive || {});
    renderRisk(ML_INSIGHTS.risk || {});
    renderCluster(ML_INSIGHTS.cluster || {});
    renderSuggestion(ML_INSIGHTS.category_suggestion || {});
    renderRules(ML_INSIGHTS.rules || []);
    renderModels(ML_INSIGHTS.models_used || []);
});

function renderOverview(descriptive, predictive) {
    document.getElementById('descriptiveTotal').textContent = formatINR(descriptive.total_spent || 0);
    document.getElementById('descriptiveTransactions').textContent = String(descriptive.transaction_count || 0);
    document.getElementById('descriptiveAvgDaily').textContent = formatINR(descriptive.avg_daily || 0);
    document.getElementById('descriptiveTrend').textContent = descriptive.trend || 'Stable';

    const dateRange = descriptive.date_range || {};
    const rangeEl = document.getElementById('insightsRange');
    if (dateRange.from && dateRange.to) {
        rangeEl.textContent = `Data range: ${dateRange.from} to ${dateRange.to}`;
    } else {
        rangeEl.textContent = 'No transactions available yet.';
    }

    document.getElementById('predictiveNext30').textContent = formatINR(predictive.next_30_days_total || 0);
    document.getElementById('predictiveGap').textContent = formatINR(predictive.expected_budget_gap || 0);

    const monthlyHistory = descriptive.monthly_history || [];
    const monthlyHistoryEl = document.getElementById('monthlyHistory');
    if (!monthlyHistory.length) {
        monthlyHistoryEl.innerHTML = '<p class="muted-text">No monthly history available.</p>';
    } else {
        monthlyHistoryEl.innerHTML = monthlyHistory.map((row) => `
            <div class="list-row">
                <span>${row.month}</span>
                <strong>${formatINR(row.amount)}</strong>
            </div>
        `).join('');
    }

    const topCategoryEl = document.getElementById('topCategoryList');
    const topCategories = descriptive.top_categories || [];
    if (!topCategories.length) {
        topCategoryEl.innerHTML = '<p class="muted-text">No category trend available.</p>';
    } else {
        topCategoryEl.innerHTML = topCategories.map((row, index) => `
            <div class="list-row">
                <span>${index + 1}. ${row.category}</span>
                <strong>${formatINR(row.amount)}</strong>
            </div>
        `).join('');
    }
}

function renderForecastChart(data, predictive) {
    const canvas = document.getElementById('forecastChart');
    const summaryEl = document.getElementById('forecastSummary');

    if (!canvas || !summaryEl || !data.length) {
        summaryEl.textContent = 'Not enough data to generate forecast.';
        return;
    }

    const labels = data.map((row) => row.date);
    const actual = data.map((row) => row.actual === null ? null : Number(row.actual || 0));
    const linear = data.map((row) => Number(row.linear_pred || 0));
    const polynomial = data.map((row) => Number(row.poly_pred || 0));

    if (forecastChart) {
        forecastChart.destroy();
    }

    forecastChart = new Chart(canvas.getContext('2d'), {
        type: 'line',
        data: {
            labels,
            datasets: [
                {
                    label: 'Actual',
                    data: actual,
                    borderColor: '#2ed573',
                    backgroundColor: 'rgba(46, 213, 115, 0.15)',
                    pointRadius: 2,
                    spanGaps: true,
                    tension: 0.3
                },
                {
                    label: 'Linear Regression',
                    data: linear,
                    borderColor: '#8b7ff4',
                    backgroundColor: 'rgba(139, 127, 244, 0.15)',
                    pointRadius: 0,
                    tension: 0.3,
                    borderWidth: 2
                },
                {
                    label: 'Polynomial Regression',
                    data: polynomial,
                    borderColor: '#ff6b6b',
                    backgroundColor: 'rgba(255, 107, 107, 0.12)',
                    pointRadius: 0,
                    borderDash: [4, 4],
                    tension: 0.3,
                    borderWidth: 2
                }
            ]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            interaction: {
                mode: 'index',
                intersect: false
            },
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
                    ticks: { maxRotation: 0, autoSkip: true, maxTicksLimit: 12 }
                }
            }
        }
    });

    const futureData = data.filter((row) => row.actual === null);
    const firstFuture = futureData[0];
    const lastActual = [...data].reverse().find((row) => row.actual !== null);

    if (firstFuture && lastActual) {
        const futureValue = Number(firstFuture.linear_pred || 0);
        const baseline = Number(lastActual.actual || 0);
        const trend = futureValue >= baseline ? 'increase' : 'decrease';
        summaryEl.textContent =
            `Forecast suggests a ${trend} from ${formatINR(baseline)} to about ${formatINR(futureValue)}. ` +
            `Projected 30-day total: ${formatINR(predictive.next_30_days_total || 0)}.`;
    } else {
        summaryEl.textContent = 'Forecast generated from historical spending behavior.';
    }
}

function renderCategoryForecast(predictive) {
    const rows = predictive.category_forecast || [];
    const listEl = document.getElementById('categoryForecastList');
    const canvas = document.getElementById('categoryForecastChart');

    if (!rows.length) {
        listEl.innerHTML = '<p class="muted-text">Category-level forecast unavailable.</p>';
        return;
    }

    listEl.innerHTML = rows.slice(0, 6).map((row) => `
        <div class="list-row">
            <span>${row.category}</span>
            <strong>${formatINR(row.predicted_amount)}</strong>
        </div>
    `).join('');

    if (categoryForecastChart) {
        categoryForecastChart.destroy();
    }

    categoryForecastChart = new Chart(canvas.getContext('2d'), {
        type: 'bar',
        data: {
            labels: rows.slice(0, 6).map((row) => row.category),
            datasets: [{
                label: 'Predicted Amount',
                data: rows.slice(0, 6).map((row) => Number(row.predicted_amount || 0)),
                backgroundColor: 'rgba(139, 127, 244, 0.45)',
                borderColor: '#8b7ff4',
                borderWidth: 1.5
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

function renderRisk(risk) {
    const riskLabel = document.getElementById('riskLabel');
    const riskProb = document.getElementById('riskProb');
    if (!riskLabel || !riskProb) {
        return;
    }

    riskLabel.textContent = risk.label || 'Unknown';
    const probability = Number(risk.probability || 0);
    riskProb.textContent = `${(probability * 100).toFixed(1)}%`;
}

function renderCluster(cluster) {
    const clusterLabel = document.getElementById('clusterLabel');
    if (!clusterLabel) {
        return;
    }

    clusterLabel.textContent = cluster.label || 'Unknown';
}

function renderSuggestion(suggestion) {
    const categoryEl = document.getElementById('suggestedCategory');
    const confidenceEl = document.getElementById('suggestedConfidence');
    if (!categoryEl || !confidenceEl) {
        return;
    }

    categoryEl.textContent = suggestion.label || 'Unknown';
    confidenceEl.textContent = `${(Number(suggestion.confidence || 0) * 100).toFixed(1)}%`;
}

function renderRules(rules) {
    const tbody = document.querySelector('#rulesTable tbody');
    if (!tbody) {
        return;
    }

    if (!rules.length) {
        tbody.innerHTML = `
            <tr>
                <td colspan="4" class="muted-text">No strong category associations found yet.</td>
            </tr>
        `;
        return;
    }

    tbody.innerHTML = rules.map((rule) => `
        <tr>
            <td>${rule.antecedent}</td>
            <td>${rule.consequent}</td>
            <td>${Number(rule.support || 0).toFixed(2)}</td>
            <td>${Number(rule.confidence || 0).toFixed(2)}</td>
        </tr>
    `).join('');
}

function renderModels(models) {
    const modelList = document.getElementById('modelList');
    if (!modelList) {
        return;
    }

    if (!models.length) {
        modelList.innerHTML = '<li>No model metadata available.</li>';
        return;
    }

    modelList.innerHTML = models.map((name) => `<li>${name}</li>`).join('');
}
