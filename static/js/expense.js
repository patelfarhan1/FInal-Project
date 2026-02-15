console.log('Expense script loaded');

const currentBudgets = typeof budgetsData !== 'undefined' ? budgetsData : [];
const INR_FORMATTER = new Intl.NumberFormat('en-IN', {
    style: 'currency',
    currency: 'INR',
    maximumFractionDigits: 2
});

function formatINR(value) {
    return INR_FORMATTER.format(Number(value || 0));
}

document.addEventListener('DOMContentLoaded', function () {
    const now = new Date();
    const dateInput = document.getElementById('expense_date');
    const timeInput = document.getElementById('expense_time');
    const categorySelect = document.getElementById('category');
    const amountInput = document.getElementById('amount');
    const submitButton = document.getElementById('submitExpenseBtn');
    const clearButton = document.getElementById('clearBtn');

    if (dateInput) {
        dateInput.value = now.toISOString().split('T')[0];
    }
    if (timeInput) {
        timeInput.value = now.toTimeString().slice(0, 5);
    }

    if (categorySelect) categorySelect.addEventListener('change', updateBudgetImpact);
    if (amountInput) amountInput.addEventListener('input', updateBudgetImpact);

    if (submitButton) {
        submitButton.addEventListener('click', function (event) {
            event.preventDefault();
            submitExpense();
        });
    }

    if (clearButton) {
        clearButton.addEventListener('click', function (event) {
            event.preventDefault();
            clearForm();
        });
    }
});

function updateBudgetImpact() {
    const category = document.getElementById('category').value;
    const amount = parseFloat(document.getElementById('amount').value) || 0;
    const impactCard = document.getElementById('budgetImpact');
    const anomalyCard = document.getElementById('anomalyAlert');

    if (!category || amount <= 0) {
        if (impactCard) impactCard.style.display = 'none';
        if (anomalyCard) anomalyCard.style.display = 'none';
        return;
    }

    const budget = currentBudgets.find((row) => row.category_name === category);
    if (!budget) {
        if (impactCard) impactCard.style.display = 'none';
        return;
    }

    const currentSpent = parseFloat(budget.spent_amount) || 0;
    const allocatedAmount = parseFloat(budget.allocated_amount) || 0;
    const afterSpent = currentSpent + amount;
    const remaining = allocatedAmount - afterSpent;
    const usagePercent = allocatedAmount > 0 ? (afterSpent / allocatedAmount) * 100 : 0;

    document.getElementById('impactCategory').textContent = category;
    document.getElementById('impactCurrentSpent').textContent = formatINR(currentSpent);
    document.getElementById('impactAfterSpent').textContent = formatINR(afterSpent);
    document.getElementById('impactRemaining').textContent = formatINR(remaining);
    document.getElementById('impactPercentage').textContent = usagePercent.toFixed(1);

    if (impactCard) impactCard.style.display = 'block';

    const remainingEl = document.getElementById('impactRemaining');
    if (remainingEl) {
        if (remaining < 0) {
            remainingEl.style.color = '#ff4757';
        } else if (usagePercent >= 80) {
            remainingEl.style.color = '#ffa502';
        } else {
            remainingEl.style.color = '#2ed573';
        }
    }

    checkAnomaly(category, amount, currentSpent, remaining);
}

function checkAnomaly(category, amount, currentSpent, remaining) {
    const anomalyCard = document.getElementById('anomalyAlert');
    const anomalyText = document.getElementById('anomalyMessage');

    const baselineAverage = currentSpent > 0 ? currentSpent / 5 : 1000;
    let isAnomaly = false;
    let message = '';

    if (amount > baselineAverage * 3 && amount > 1000) {
        isAnomaly = true;
        message =
            `This expense (${formatINR(amount)}) is much higher than your usual ${category} spend ` +
            `(${formatINR(baselineAverage)} average).`;
    }

    if (remaining < 0) {
        isAnomaly = true;
        message = `This entry exceeds your ${category} budget by ${formatINR(Math.abs(remaining))}.`;
    }

    if (!isAnomaly && remaining >= 0 && remaining < amount * 0.2) {
        isAnomaly = true;
        message = `Only ${formatINR(remaining)} remains in your ${category} budget after this expense.`;
    }

    if (isAnomaly) {
        anomalyText.textContent = message;
        anomalyCard.style.display = 'block';
    } else {
        anomalyCard.style.display = 'none';
    }
}

function submitExpense() {
    const payload = {
        category: document.getElementById('category').value,
        amount: parseFloat(document.getElementById('amount').value),
        description: document.getElementById('description').value.trim(),
        date: document.getElementById('expense_date').value,
        time: document.getElementById('expense_time').value
    };

    if (!payload.category || !payload.amount || payload.amount <= 0 || !payload.description || !payload.date || !payload.time) {
        showMessage('Please complete all expense fields correctly.', 'error');
        return;
    }

    showMessage('Adding expense...', 'info');

    fetch('/add-expense', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json'
        },
        body: JSON.stringify(payload)
    })
        .then((response) => response.json())
        .then((result) => {
            if (result.success) {
                showMessage('Expense added successfully.', 'success');
                setTimeout(() => {
                    window.location.href = '/my-expenses';
                }, 1000);
            } else {
                showMessage(result.message || 'Failed to add expense.', 'error');
            }
        })
        .catch(() => {
            showMessage('Server error while adding expense.', 'error');
        });
}

function clearForm() {
    document.getElementById('category').value = '';
    document.getElementById('amount').value = '';
    document.getElementById('description').value = '';

    const now = new Date();
    document.getElementById('expense_date').value = now.toISOString().split('T')[0];
    document.getElementById('expense_time').value = now.toTimeString().slice(0, 5);

    document.getElementById('budgetImpact').style.display = 'none';
    document.getElementById('anomalyAlert').style.display = 'none';
    hideMessage();
}

function showMessage(text, type) {
    const messageEl = document.getElementById('expenseMessage');
    if (!messageEl) {
        return;
    }

    messageEl.textContent = text;
    messageEl.className = `message ${type}`;
    messageEl.style.display = 'block';
}

function hideMessage() {
    const messageEl = document.getElementById('expenseMessage');
    if (!messageEl) {
        return;
    }
    messageEl.style.display = 'none';
}
