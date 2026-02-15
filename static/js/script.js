// Form validation and submission handling
document.addEventListener('DOMContentLoaded', function () {
    const registerForm = document.getElementById('registerForm');

    if (registerForm) {
        registerForm.addEventListener('submit', handleRegistration);
    }

    // Real-time validation
    const phoneInput = document.getElementById('phone');
    const passwordInput = document.getElementById('password');
    const budgetInput = document.getElementById('total_budget');
    const incomeInput = document.getElementById('monthly_income');

    if (phoneInput) {
        phoneInput.addEventListener('input', validatePhone);
    }

    if (passwordInput) {
        passwordInput.addEventListener('input', validatePassword);
    }

    if (budgetInput && incomeInput) {
        budgetInput.addEventListener('input', () =>
            validateBudget(budgetInput, incomeInput)
        );
    }
});

// ---------------- VALIDATION FUNCTIONS ----------------

function validatePhone(event) {
    const phone = event.target.value;
    const phoneRegex = /^[0-9]{0,10}$/;

    // Allow only numbers
    if (!phoneRegex.test(phone)) {
        event.target.value = phone.slice(0, -1);
    }

    // Style feedback
    event.target.style.borderColor =
        phone.length === 10 ? '#2ed573' : '#2d2d44';
}

function validatePassword(event) {
    const password = event.target.value;
    const hasUpper = /[A-Z]/.test(password);
    const hasLower = /[a-z]/.test(password);
    const hasDigit = /[0-9]/.test(password);
    const isLongEnough = password.length >= 8;

    if (hasUpper && hasLower && hasDigit && isLongEnough) {
        event.target.style.borderColor = '#2ed573';
    } else if (password.length > 0) {
        event.target.style.borderColor = '#ff4757';
    } else {
        event.target.style.borderColor = '#2d2d44';
    }
}

function validateBudget(budgetInput, incomeInput) {
    const budget = parseFloat(budgetInput.value) || 0;
    const income = parseFloat(incomeInput.value) || 0;

    if (budget > income) {
        budgetInput.style.borderColor = '#ff4757';
        showMessage('Budget cannot exceed income!', 'error');
    } else {
        budgetInput.style.borderColor = '#2ed573';
        hideMessage();
    }
}

// ---------------- FORM SUBMISSION ----------------

function handleRegistration(event) {
    event.preventDefault();

    const formData = new FormData(event.target);

    const phone = formData.get('phone');
    const password = formData.get('password');
    const budget = parseFloat(formData.get('total_budget'));
    const income = parseFloat(formData.get('monthly_income'));

    // Phone validation
    if (!/^[0-9]{10}$/.test(phone)) {
        showMessage('Please enter a valid 10-digit phone number', 'error');
        return;
    }

    // Password validation
    if (
        password.length < 8 ||
        !/[A-Z]/.test(password) ||
        !/[a-z]/.test(password) ||
        !/[0-9]/.test(password)
    ) {
        showMessage(
            'Password must be 8+ chars with uppercase, lowercase & digit',
            'error'
        );
        return;
    }

    // Budget validation
    if (budget > income) {
        showMessage('Total budget cannot exceed monthly income', 'error');
        return;
    }

    // -------- FILE VALIDATION (UPDATED) --------
    const profilePicInput = document.getElementById('profile_pic');
    const profilePic = profilePicInput?.files[0];

    if (profilePic) {
        const maxSize = 2 * 1024 * 1024; // 2MB
        const allowedTypes = ['image/jpeg', 'image/jpg', 'image/png'];

        if (profilePic.size > maxSize) {
            showMessage('Profile picture must be less than 2MB', 'error');
            return;
        }

        if (!allowedTypes.includes(profilePic.type)) {
            showMessage('Only JPG and PNG images allowed', 'error');
            return;
        }
    }

    // Submit form
    submitForm(formData);
}

// ---------------- AJAX SUBMISSION ----------------

function submitForm(formData) {
    showMessage('Creating your account...', 'success');

    fetch('/register', {
        method: 'POST',
        body: formData
    })
        .then(response => response.json())
        .then(data => {
            if (data.success) {
                showMessage(data.message, 'success');
                setTimeout(() => {
                    window.location.href = '/login';
                }, 2000);
            } else {
                showMessage(data.message, 'error');
            }
        })
        .catch(error => {
            console.error('Error:', error);
            showMessage('Registration failed. Please try again.', 'error');
        });
}

// ---------------- MESSAGE HANDLING ----------------

function showMessage(text, type) {
    const messageDiv = document.getElementById('message');
    messageDiv.textContent = text;
    messageDiv.className = 'message ' + type;
    messageDiv.style.display = 'block';
}

function hideMessage() {
    const messageDiv = document.getElementById('message');
    messageDiv.style.display = 'none';
}
