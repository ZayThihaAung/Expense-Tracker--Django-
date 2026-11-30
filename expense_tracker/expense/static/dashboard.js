const signOutBtn = document.querySelector('.btn-signout');
const avatarInput = document.getElementById('avatar-input');
const profilePicContainer = document.querySelector('.profile-pic');
const removeAvatarBtn = document.querySelector('.btn-remove');

let currentUser = null;
let currentProfilePicBase64 = null;

// Default fallback SVG icon
const defaultSvg = `
    <svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" fill="currentColor" class="bi bi-person-fill" viewBox="0 0 16 16">
        <path d="M3 14s-1 0-1-1 1-4 6-4 6 3 6 4-1 1-1 1zm5-6a3 3 0 1 0 0-6 3 3 0 0 0 0 6"/>
    </svg>
`;

// Initialize Dashboard and check authentication
const init = async () => {
    const { data: { session }, error: sessionError } = await window.supabaseClient.auth.getSession();
    if (sessionError || !session) {
        window.location.href = '../../html/Authentication/login.html';
        return;
    }
    currentUser = session.user;
    await loadUserProfile(currentUser.id, currentUser.email);
};

// Fetch user profile from public.user table
const loadUserProfile = async (userId, email) => {
    const { data, error } = await window.supabaseClient
        .from('user')
        .select('*')
        .eq('id', userId)
        .maybeSingle();

    if (error) {
        console.error('Error fetching user profile:', error);
    }

    const displayName = data?.display_name || 'Guest User';
    currentProfilePicBase64 = data?.profile_pic || null;

    document.getElementById('display-username').textContent = displayName;
    document.getElementById('display-email').textContent = email;

    if (currentProfilePicBase64) {
        profilePicContainer.innerHTML = `<img src="${currentProfilePicBase64}" alt="Avatar" style="width: 100%; height: 100%; object-fit: cover; border-radius: 50%;">`;
    } else {
        profilePicContainer.innerHTML = defaultSvg;
    }
};

// Handle the "Sign Out" button click event
signOutBtn.addEventListener('click', async function() {
    let result = confirm('Are you sure you want to sign out?');
    if (result) {
        await window.supabaseClient.auth.signOut();
        window.location.href = '../../html/Authentication/login.html';
    }
});

// Preview image when user selects a file
if (avatarInput) {
    avatarInput.addEventListener('change', function(event) {
        const file = event.target.files[0];
        if (file) {
            const reader = new FileReader();
            reader.onload = function(e) {
                currentProfilePicBase64 = e.target.result;
                profilePicContainer.innerHTML = `<img src="${currentProfilePicBase64}" alt="Avatar" style="width: 100%; height: 100%; object-fit: cover; border-radius: 50%;">`;
            };
            reader.readAsDataURL(file);
        }
    });
}

// Reset image back to default SVG
if (removeAvatarBtn) {
    removeAvatarBtn.addEventListener('click', function() {
        currentProfilePicBase64 = null;
        profilePicContainer.innerHTML = defaultSvg;
        if (avatarInput) avatarInput.value = ''; // Reset file input
    });
}

// Function to handle the "Customize" button click event
document.getElementById('action-btn').addEventListener('click', async function() {
    const btn = this;
    const container = document.getElementById('info-container');
    
    if (btn.textContent === 'Customize') {
        // Gather current inner text strings
        const currentUsername = document.getElementById('display-username').textContent;
        const currentEmail = document.getElementById('display-email').textContent;

        // Clear display text structure inside container block
        container.innerHTML = '';

        // 1. Build Email input row components (Read-only since Supabase Auth handles email changes)
        const emailGroup = document.createElement('div');
        emailGroup.className = 'form-group';
        emailGroup.innerHTML = `
            <label for="input-email">Email (Cannot be modified here)</label>
            <input type="email" id="input-email" class="form-control-custom" value="${currentEmail}" disabled readonly style="background-color: #e9ecef; cursor: not-allowed;">
        `;

        // 2. Build Display name/Username row components
        const userGroup = document.createElement('div');
        userGroup.className = 'form-group';
        userGroup.innerHTML = `
            <label for="input-username">Display name</label>
            <input type="text" id="input-username" class="form-control-custom" value="${currentUsername}" placeholder="${currentUsername}">
        `;

        // 3. Build Password element row (empty by default, update only if filled)
        const passGroup = document.createElement('div');
        passGroup.className = 'form-group';
        passGroup.innerHTML = `
            <label for="input-password">New Password (leave empty to keep current)</label>
            <input type="password" id="input-password" class="form-control-custom" placeholder="••••••••">
        `;

        // Append to form space
        container.appendChild(emailGroup);
        container.appendChild(userGroup);
        container.appendChild(passGroup);

        // Turn button text to Save Changes action state
        btn.textContent = 'Save changes';
        
    } else if (btn.textContent === 'Save changes') {
        btn.disabled = true;
        btn.textContent = 'Saving...';

        const updatedUsername = document.getElementById('input-username').value.trim() || document.getElementById('input-username').placeholder;
        const updatedPassword = document.getElementById('input-password').value;

        try {
            // 1. Update user details in the public.user table
            const { error: profileError } = await window.supabaseClient
                .from('user')
                .upsert({
                    id: currentUser.id,
                    email: currentUser.email,
                    display_name: updatedUsername,
                    profile_pic: currentProfilePicBase64
                });

            if (profileError) {
                alert('Error updating profile: ' + profileError.message);
                throw profileError;
            }

            // 2. Update password in Supabase Auth if a new one is provided
            if (updatedPassword) {
                const { error: authError } = await window.supabaseClient.auth.updateUser({
                    password: updatedPassword
                });

                if (authError) {
                    alert('Error updating password: ' + authError.message);
                    throw authError;
                } else {
                    alert('Password updated successfully!');
                }
            }

            // Revert UI fields block structures cleanly back to raw readable values
            container.innerHTML = `
                <div class="form-group">
                    <label>Username</label>
                    <div class="username field-display" id="display-username">${updatedUsername}</div>
                </div>
                <div class="form-group">
                    <label>Email</label>
                    <div class="email field-display" id="display-email">${currentUser.email}</div>
                </div>
            `;

            // Switch button identity text back to primary
            btn.textContent = 'Customize';
        } catch (err) {
            console.error('Failed to save profile changes:', err);
            // Re-fetch profile to restore current state
            await loadUserProfile(currentUser.id, currentUser.email);
            btn.textContent = 'Customize';
        } finally {
            btn.disabled = false;
        }
    }
});

// Run init function on page load
init();