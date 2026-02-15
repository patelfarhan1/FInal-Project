document.addEventListener('DOMContentLoaded', function () {
    const form = document.getElementById('profileForm');
    const fileInput = document.getElementById('profile_pic');
    const removePhotoInput = document.getElementById('remove_profile_pic');
    const photoPreview = document.getElementById('photoPreview');
    const photoFallback = document.getElementById('photoFallback');
    const originalPhotoSrc = photoPreview ? (photoPreview.dataset.originalSrc || '').trim() : '';

    if (fileInput) {
        fileInput.addEventListener('change', function () {
            const file = fileInput.files && fileInput.files[0];
            if (!file) {
                return;
            }

            const maxSize = 2 * 1024 * 1024;
            const allowedTypes = ['image/jpeg', 'image/jpg', 'image/png'];
            if (file.size > maxSize) {
                showProfileMessage('Profile picture must be less than 2 MB.', 'error');
                fileInput.value = '';
                return;
            }
            if (!allowedTypes.includes(file.type)) {
                showProfileMessage('Only JPG and PNG images are allowed.', 'error');
                fileInput.value = '';
                return;
            }

            const reader = new FileReader();
            reader.onload = function (event) {
                if (photoPreview) {
                    photoPreview.src = event.target.result;
                    photoPreview.classList.remove('hidden');
                }
                if (photoFallback) {
                    photoFallback.classList.add('hidden');
                }
                if (removePhotoInput) {
                    removePhotoInput.checked = false;
                }
            };
            reader.readAsDataURL(file);
        });
    }

    if (removePhotoInput) {
        removePhotoInput.addEventListener('change', function () {
            if (removePhotoInput.checked) {
                if (fileInput) {
                    fileInput.value = '';
                }
                if (photoPreview) {
                    photoPreview.classList.add('hidden');
                    photoPreview.src = '';
                }
                if (photoFallback) {
                    photoFallback.classList.remove('hidden');
                }
                return;
            }

            if (photoPreview && originalPhotoSrc) {
                photoPreview.src = originalPhotoSrc;
                photoPreview.classList.remove('hidden');
            }
            if (photoFallback && originalPhotoSrc) {
                photoFallback.classList.add('hidden');
            }
        });
    }

    if (form) {
        form.addEventListener('submit', handleProfileSubmit);
    }
});

function handleProfileSubmit(event) {
    event.preventDefault();
    const form = event.target;
    const formData = new FormData(form);

    const fullName = (formData.get('full_name') || '').trim();
    const email = (formData.get('email') || '').trim().toLowerCase();
    const phone = (formData.get('phone') || '').trim();
    const occupation = (formData.get('occupation') || '').trim();
    const monthlyIncome = Number(formData.get('monthly_income') || 0);
    const totalBudget = Number(formData.get('total_budget') || 0);
    const currentPassword = (formData.get('current_password') || '').trim();
    const newPassword = (formData.get('new_password') || '').trim();
    const confirmNewPassword = (formData.get('confirm_new_password') || '').trim();

    if (!fullName || !email || !phone || !occupation) {
        showProfileMessage('Please fill all required fields.', 'error');
        return;
    }

    if (!/^[0-9]{10}$/.test(phone)) {
        showProfileMessage('Phone must be exactly 10 digits.', 'error');
        return;
    }

    if (monthlyIncome < 0 || totalBudget < 0) {
        showProfileMessage('Income and budget must be non-negative.', 'error');
        return;
    }

    if (totalBudget > monthlyIncome) {
        showProfileMessage('Budget cannot exceed monthly income.', 'error');
        return;
    }

    if (typeof PROFILE_ALLOCATED_TOTAL === 'number' && totalBudget < PROFILE_ALLOCATED_TOTAL) {
        showProfileMessage('Total budget is below current category allocations. Adjust budgets first.', 'error');
        return;
    }

    if (confirmNewPassword && !newPassword) {
        showProfileMessage('Enter a new password before confirming it.', 'error');
        return;
    }

    if (currentPassword || newPassword) {
        if (!currentPassword || !newPassword) {
            showProfileMessage('Both current and new password are required for password change.', 'error');
            return;
        }

        if (newPassword !== confirmNewPassword) {
            showProfileMessage('New password and confirmation do not match.', 'error');
            return;
        }

        const validPassword =
            newPassword.length >= 8 &&
            /[A-Z]/.test(newPassword) &&
            /[a-z]/.test(newPassword) &&
            /[0-9]/.test(newPassword);
        if (!validPassword) {
            showProfileMessage('New password must be 8+ chars with uppercase, lowercase, and digit.', 'error');
            return;
        }
    }

    showProfileMessage('Saving profile...', 'info');

    fetch('/profile', {
        method: 'POST',
        body: formData
    })
        .then(function (response) { return response.json(); })
        .then(function (data) {
            if (data.success) {
                showProfileMessage(data.message || 'Profile updated successfully.', 'success');
                setTimeout(function () {
                    window.location.reload();
                }, 700);
                return;
            }
            showProfileMessage(data.message || 'Profile update failed.', 'error');
        })
        .catch(function () {
            showProfileMessage('Server error while updating profile.', 'error');
        });
}

function showProfileMessage(text, type) {
    const messageEl = document.getElementById('profileMessage');
    if (!messageEl) return;
    messageEl.textContent = text;
    messageEl.className = 'message ' + type;
}
