console.log('Budget script loaded');

const CATEGORIES = [
    'food',
    'transport',
    'entertainment',
    'bills',
    'shopping',
    'healthcare',
    'education',
    'miscellaneous'
];

const INR_FORMATTER = new Intl.NumberFormat('en-IN', {
    style: 'currency',
    currency: 'INR',
    maximumFractionDigits: 2
});

let userBudgetAmount = 0;

function formatINR(value) {
    return INR_FORMATTER.format(Number(value || 0));
}

document.addEventListener('DOMContentLoaded', function () {
    const budgetEl = document.querySelector('.total-budget');
    const form = document.getElementById('budgetForm');
    const submitButton = document.getElementById('submitBtn');
    const resetButton = document.getElementById('resetBtn');

    if (budgetEl) {
        const normalized = budgetEl.textContent.replace(/[^0-9.]/g, '');
        userBudgetAmount = parseFloat(normalized) || 0;
        budgetEl.textContent = formatINR(userBudgetAmount);
    }

    CATEGORIES.forEach((name) => {
        const input = document.getElementById(name);
        if (!input) {
            return;
        }

        input.addEventListener('input', updateCalculations);
        input.addEventListener('keydown', function (event) {
            if (event.key === 'Enter') {
                event.preventDefault();
            }
        });
    });

    if (submitButton) {
        submitButton.addEventListener('click', function (event) {
            event.preventDefault();
            saveBudgetData();
        });
    }

    if (form) {
        form.addEventListener('submit', function (event) {
            event.preventDefault();
            saveBudgetData();
        });
    }

    if (resetButton) {
        resetButton.addEventListener('click', function (event) {
            event.preventDefault();
            clearAllFields();
        });
    }

    updateCalculations();
});

function updateCalculations() {
    let total = 0;

    CATEGORIES.forEach((name) => {
        const input = document.getElementById(name);
        if (!input) {
            return;
        }

        const value = parseFloat(input.value) || 0;
        total += value;

        const percentage = userBudgetAmount > 0 ? (value / userBudgetAmount) * 100 : 0;
        const info = document.getElementById(`${name}-info`);
        if (info) {
            info.textContent = `${formatINR(value)} (${percentage.toFixed(1)}%)`;
        }

        if (value > userBudgetAmount) {
            input.classList.add('invalid');
            input.classList.remove('valid');
        } else if (value > 0) {
            input.classList.add('valid');
            input.classList.remove('invalid');
        } else {
            input.classList.remove('valid', 'invalid');
        }
    });

    const remaining = userBudgetAmount - total;
    const usedPercent = userBudgetAmount > 0 ? (total / userBudgetAmount) * 100 : 0;

    const allocatedEl = document.getElementById('totalAllocated');
    const remainingEl = document.getElementById('totalRemaining');
    const percentEl = document.getElementById('percentageUsed');
    const progressBar = document.getElementById('progressBar');

    if (allocatedEl) allocatedEl.textContent = formatINR(total);
    if (remainingEl) remainingEl.textContent = formatINR(remaining);
    if (percentEl) percentEl.textContent = `${usedPercent.toFixed(1)}%`;
    if (progressBar) progressBar.style.width = `${Math.min(usedPercent, 100)}%`;

    if (total > userBudgetAmount) {
        showMessage(`Allocation exceeds budget by ${formatINR(total - userBudgetAmount)}.`, 'error');
    } else if (total === userBudgetAmount && total > 0) {
        showMessage('Budget allocation is perfectly balanced.', 'success');
    } else if (total > 0) {
        showMessage(`${formatINR(remaining)} remaining for allocation.`, 'info');
    } else {
        hideMessage();
    }
}

function saveBudgetData() {
    const data = {};
    let total = 0;

    CATEGORIES.forEach((name) => {
        const input = document.getElementById(name);
        const value = parseFloat(input && input.value) || 0;
        data[name] = value;
        total += value;
    });

    if (total <= 0) {
        showMessage('Enter at least one category amount.', 'error');
        return;
    }

    if (total > userBudgetAmount) {
        showMessage('Total allocation exceeds monthly budget.', 'error');
        return;
    }

    showMessage('Saving budget allocation...', 'info');

    fetch('/budgets', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json'
        },
        body: JSON.stringify(data)
    })
        .then((response) => response.json())
        .then((result) => {
            if (result.success) {
                showMessage(result.message || 'Budget saved successfully.', 'success');
                setTimeout(() => window.location.reload(), 1000);
            } else {
                showMessage(result.message || 'Failed to save budget.', 'error');
            }
        })
        .catch(() => {
            showMessage('Server error while saving budget.', 'error');
        });
}

function clearAllFields() {
    CATEGORIES.forEach((name) => {
        const input = document.getElementById(name);
        if (input) {
            input.value = '';
            input.classList.remove('valid', 'invalid');
        }

        const info = document.getElementById(`${name}-info`);
        if (info) {
            info.textContent = 'INR 0.00 (0.0%)';
        }
    });

    const allocatedEl = document.getElementById('totalAllocated');
    const remainingEl = document.getElementById('totalRemaining');
    const percentEl = document.getElementById('percentageUsed');
    const progressBar = document.getElementById('progressBar');

    if (allocatedEl) allocatedEl.textContent = formatINR(0);
    if (remainingEl) remainingEl.textContent = formatINR(userBudgetAmount);
    if (percentEl) percentEl.textContent = '0.0%';
    if (progressBar) progressBar.style.width = '0%';

    hideMessage();
}

function showMessage(text, type) {
    const messageEl = document.getElementById('budgetMessage');
    if (!messageEl) {
        return;
    }

    messageEl.textContent = text;
    messageEl.className = `message ${type}`;
    messageEl.style.display = 'block';
}

function hideMessage() {
    const messageEl = document.getElementById('budgetMessage');
    if (!messageEl) {
        return;
    }
    messageEl.style.display = 'none';
}
