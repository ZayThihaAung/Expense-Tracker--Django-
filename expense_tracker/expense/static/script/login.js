const authForm = document.querySelector('#auth-form');
const modeInput = document.querySelector('#auth-mode');
const nameGroup = document.querySelector('#group-name');
const confirmPasswordGroup = document.querySelector('#group-confirm-password');
const nameInput = document.querySelector('#name');
const confirmPasswordInput = document.querySelector('#confirm-password');
const signInButton = document.querySelector('#btn-signin');
const signUpButton = document.querySelector('#btn-signup');
const submitButton = document.querySelector('#btn-submit');
const authTitle = document.querySelector('#auth-title');

const setMode = (mode) => {
    const signingUp = mode === 'signup';
    modeInput.value = mode;
    nameGroup.classList.toggle('hidden', !signingUp);
    confirmPasswordGroup.classList.toggle('hidden', !signingUp);
    nameInput.required = signingUp;
    confirmPasswordInput.required = signingUp;
    signInButton.classList.toggle('active', !signingUp);
    signUpButton.classList.toggle('active', signingUp);
    submitButton.textContent = signingUp ? 'Create account' : 'Sign in';
    authTitle.textContent = signingUp ? 'Create your Spendly account' : 'Welcome to Spendly';
};

signInButton.addEventListener('click', () => setMode('signin'));
signUpButton.addEventListener('click', () => setMode('signup'));
setMode(modeInput.value);
