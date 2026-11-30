const groupUsername = document.getElementById('group-username');
const btnSubmit = document.getElementById('btn-submit');
const authTitle = document.getElementById('auth-title');
const authForm = document.getElementById('auth-form');
const messageBox = document.getElementById('message-box');

let currentMode = 'signin';

// Toggle Setup between Sign In / Sign Up
function setMode(mode) {
  currentMode = mode;
  messageBox.textContent = ''; // Clear prior notices

  const btnSignIn = document.getElementById('btn-signin');
  const btnSignUp = document.getElementById('btn-signup');

  if (mode === 'signin') {
    btnSignIn.classList.add('active');
    btnSignUp.classList.remove('active');
    groupUsername.classList.add('hidden');
    document.getElementById('username').removeAttribute('required');
    
    authTitle.textContent = 'Welcome to Expense Tracker';
    btnSubmit.textContent = 'Sign in';
  } else {
    btnSignUp.classList.add('active');
    btnSignIn.classList.remove('active');
    groupUsername.classList.remove('hidden');
    document.getElementById('username').setAttribute('required', 'true');

    authTitle.textContent = 'Create an Account';
    btnSubmit.textContent = 'Sign up';
  }
}

// 2. Handle Form Submission
authForm.addEventListener('submit', async (e) => {
  e.preventDefault();
  messageBox.textContent = '';
  
  const email = document.getElementById('email').value.trim();
  const password = document.getElementById('password').value;
  const username = document.getElementById('username').value.trim();

  btnSubmit.disabled = true;
  const originalBtnText = btnSubmit.textContent;
  btnSubmit.textContent = currentMode === 'signup' ? 'Signing up...' : 'Signing in...';

  try {
    if (currentMode === 'signup') {
      // ---- Supabase Sign Up ----
      const { data, error } = await window.supabaseClient.auth.signUp({
        email,
        password
      });

      if (error) {
        showMessage(error.message, 'error');
        btnSubmit.disabled = false;
        btnSubmit.textContent = originalBtnText;
        return;
      }

      const user = data.user;
      if (user) {
        // Insert public profile information into public.user table
        const { error: profileError } = await window.supabaseClient
          .from('user')
          .insert({
            id: user.id,
            email: email,
            display_name: username
          });

        if (profileError) {
          console.error('Error creating user profile:', profileError);
          showMessage(`Account created, but profile setup failed: ${profileError.message}`, 'error');
        } else {
          showMessage(`Success! Account created for ${username} (${email}). Please sign in.`, 'success');
        }

        // Switch back to sign in automatically after registering
        setTimeout(() => {
          setMode('signin');
        }, 2500);
      } else {
        showMessage('Registration succeeded! Please check your email for confirmation.', 'success');
      }

    } else {
      // ---- Supabase Sign In ----
      const { data, error } = await window.supabaseClient.auth.signInWithPassword({
        email,
        password
      });

      if (error) {
        showMessage(error.message, 'error');
        btnSubmit.disabled = false;
        btnSubmit.textContent = originalBtnText;
        return;
      }

      showMessage('Logged in successfully!', 'success');
      setTimeout(() => {
        window.location.href = '../main.html';
      }, 1000);
    }
  } catch (err) {
    console.error('Auth error:', err);
    showMessage('An unexpected error occurred. Please try again.', 'error');
  } finally {
    btnSubmit.disabled = false;
    btnSubmit.textContent = originalBtnText;
  }
});

function showMessage(text, type) {
  messageBox.textContent = text;
  messageBox.className = `message ${type}`;
}

// 3. Auto-redirect if already logged in
const checkSession = async () => {
  const { data: { session } } = await window.supabaseClient.auth.getSession();
  if (session) {
    window.location.href = '../main.html';
  }
};
checkSession();