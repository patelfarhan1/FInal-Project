console.log('My Expenses script loaded');

const INR_FORMATTER = new Intl.NumberFormat('en-IN', {
    style: 'currency',
    currency: 'INR',
    maximumFractionDigits: 2
});

function formatINR(value) {
    return INR_FORMATTER.format(Number(value || 0));
}

const transactions = allTransactions || [];
let filteredTransactions = [];
let currentPage = 1;
const itemsPerPage = 10;

document.addEventListener('DOMContentLoaded', function () {
    filteredTransactions = [...transactions];
    calculateStats();
    displayTransactions();

    document.getElementById('applyFilters').addEventListener('click', applyFilters);
    document.getElementById('clearFilters').addEventListener('click', clearFilters);
    document.getElementById('exportBtn').addEventListener('click', exportToCSV);
});

function calculateStats() {
    let total = 0;
    let todayTotal = 0;
    let monthTotal = 0;

    const today = new Date().toISOString().split('T')[0];
    const thisMonth = today.slice(0, 7);

    transactions.forEach((row) => {
        const amount = parseFloat(row.amount || 0);
        total += amount;

        if (row.date === today) {
            todayTotal += amount;
        }
        if (String(row.date || '').startsWith(thisMonth)) {
            monthTotal += amount;
        }
    });

    document.getElementById('totalSpent').textContent = formatINR(total);
    document.getElementById('totalCount').textContent = String(transactions.length);
    document.getElementById('monthSpent').textContent = formatINR(monthTotal);
    document.getElementById('todaySpent').textContent = formatINR(todayTotal);
}

function applyFilters() {
    const category = document.getElementById('filterCategory').value;
    const fromDate = document.getElementById('filterFromDate').value;
    const toDate = document.getElementById('filterToDate').value;
    const minAmount = parseFloat(document.getElementById('filterMinAmount').value) || 0;
    const maxAmount = parseFloat(document.getElementById('filterMaxAmount').value) || Infinity;
    const search = document.getElementById('filterSearch').value.trim().toLowerCase();

    filteredTransactions = transactions.filter((row) => {
        if (category && row.category !== category) return false;
        if (fromDate && row.date < fromDate) return false;
        if (toDate && row.date > toDate) return false;

        const amount = parseFloat(row.amount || 0);
        if (amount < minAmount || amount > maxAmount) return false;

        if (search && !String(row.description || '').toLowerCase().includes(search)) return false;

        return true;
    });

    currentPage = 1;
    displayTransactions();
}

function clearFilters() {
    document.getElementById('filterCategory').value = '';
    document.getElementById('filterFromDate').value = '';
    document.getElementById('filterToDate').value = '';
    document.getElementById('filterMinAmount').value = '';
    document.getElementById('filterMaxAmount').value = '';
    document.getElementById('filterSearch').value = '';

    filteredTransactions = [...transactions];
    currentPage = 1;
    displayTransactions();
}

function displayTransactions() {
    const body = document.getElementById('expensesTableBody');
    const resultCount = document.getElementById('resultsCount');
    const noData = document.getElementById('noExpenses');
    const tableWrap = document.getElementById('expensesTableWrapper');

    if (!filteredTransactions.length) {
        noData.style.display = 'block';
        tableWrap.style.display = 'none';
        resultCount.textContent = 'No expenses found';
        body.innerHTML = '';
        renderPagination(0);
        return;
    }

    noData.style.display = 'none';
    tableWrap.style.display = 'block';

    const totalPages = Math.ceil(filteredTransactions.length / itemsPerPage);
    const startIdx = (currentPage - 1) * itemsPerPage;
    const endIdx = Math.min(startIdx + itemsPerPage, filteredTransactions.length);
    const pageRows = filteredTransactions.slice(startIdx, endIdx);

    resultCount.textContent = `Showing ${startIdx + 1}-${endIdx} of ${filteredTransactions.length} expenses`;
    body.innerHTML = '';

    pageRows.forEach((row) => {
        const tr = document.createElement('tr');

        const dateCell = document.createElement('td');
        dateCell.className = 'date-cell';
        dateCell.textContent = `${formatDate(row.date)} ${row.time}`;
        tr.appendChild(dateCell);

        const categoryCell = document.createElement('td');
        const badge = document.createElement('span');
        badge.className = 'category-badge';
        badge.textContent = row.category;
        badge.style.background = getCategoryColor(row.category);
        categoryCell.appendChild(badge);
        tr.appendChild(categoryCell);

        const descriptionCell = document.createElement('td');
        descriptionCell.textContent = row.description;
        tr.appendChild(descriptionCell);

        const amountCell = document.createElement('td');
        amountCell.className = 'amount-cell';
        amountCell.textContent = formatINR(row.amount);
        tr.appendChild(amountCell);

        const actionCell = document.createElement('td');
        const deleteBtn = document.createElement('button');
        deleteBtn.className = 'action-btn btn-delete';
        deleteBtn.textContent = 'Delete';
        deleteBtn.addEventListener('click', function () {
            deleteTransaction(row._id);
        });
        actionCell.appendChild(deleteBtn);
        tr.appendChild(actionCell);

        body.appendChild(tr);
    });

    renderPagination(totalPages);
}

function renderPagination(totalPages) {
    const pagination = document.getElementById('pagination');
    pagination.innerHTML = '';

    if (totalPages <= 1) {
        return;
    }

    const prevButton = document.createElement('button');
    prevButton.className = 'page-btn';
    prevButton.textContent = 'Previous';
    prevButton.disabled = currentPage === 1;
    prevButton.addEventListener('click', function () {
        if (currentPage > 1) {
            currentPage -= 1;
            displayTransactions();
        }
    });
    pagination.appendChild(prevButton);

    const startPage = Math.max(1, currentPage - 2);
    const endPage = Math.min(totalPages, currentPage + 2);

    for (let i = startPage; i <= endPage; i += 1) {
        const pageButton = document.createElement('button');
        pageButton.className = `page-btn${i === currentPage ? ' active' : ''}`;
        pageButton.textContent = String(i);
        pageButton.addEventListener('click', function () {
            currentPage = i;
            displayTransactions();
        });
        pagination.appendChild(pageButton);
    }

    const nextButton = document.createElement('button');
    nextButton.className = 'page-btn';
    nextButton.textContent = 'Next';
    nextButton.disabled = currentPage === totalPages;
    nextButton.addEventListener('click', function () {
        if (currentPage < totalPages) {
            currentPage += 1;
            displayTransactions();
        }
    });
    pagination.appendChild(nextButton);
}

function deleteTransaction(transactionId) {
    const confirmed = confirm('Are you sure you want to delete this expense?');
    if (!confirmed) {
        return;
    }

    fetch('/delete-expense', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json'
        },
        body: JSON.stringify({ transaction_id: transactionId })
    })
        .then((response) => response.json())
        .then((result) => {
            if (result.success) {
                alert('Expense deleted successfully.');
                window.location.reload();
            } else {
                alert(`Failed to delete expense: ${result.message}`);
            }
        })
        .catch(() => {
            alert('Server error while deleting expense.');
        });
}

function exportToCSV() {
    if (!filteredTransactions.length) {
        alert('No expenses to export.');
        return;
    }

    let csv = 'Date,Time,Category,Description,Amount\n';
    filteredTransactions.forEach((row) => {
        csv += `${row.date},${row.time},${row.category},"${row.description}",${row.amount}\n`;
    });

    const blob = new Blob([csv], { type: 'text/csv' });
    const url = window.URL.createObjectURL(blob);
    const link = document.createElement('a');
    link.href = url;
    link.download = `expenses_${new Date().toISOString().split('T')[0]}.csv`;
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
    window.URL.revokeObjectURL(url);
}

function formatDate(dateString) {
    const date = new Date(dateString);
    const months = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
    return `${date.getDate()} ${months[date.getMonth()]} ${date.getFullYear()}`;
}

function getCategoryColor(category) {
    const colors = {
        Food: 'rgba(255, 165, 2, 0.2)',
        Transport: 'rgba(46, 213, 115, 0.2)',
        Entertainment: 'rgba(255, 71, 87, 0.2)',
        Bills: 'rgba(139, 127, 244, 0.2)',
        Shopping: 'rgba(255, 107, 129, 0.2)',
        Healthcare: 'rgba(112, 161, 255, 0.2)',
        Education: 'rgba(94, 114, 228, 0.2)',
        Miscellaneous: 'rgba(160, 160, 184, 0.2)'
    };
    return colors[category] || 'rgba(160, 160, 184, 0.2)';
}
