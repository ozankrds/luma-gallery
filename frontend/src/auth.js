import { InteractionRequiredAuthError, PublicClientApplication } from '@azure/msal-browser';

const env = import.meta.env;
export const localMode = env.DEV && env.VITE_AUTH_MODE !== 'entra';
const tenant = env.VITE_ENTRA_TENANT_ID;
const clientId = env.VITE_ENTRA_SPA_CLIENT_ID;
const apiId = env.VITE_ENTRA_API_CLIENT_ID;
export const configurationError = !localMode && (!tenant || !clientId || !apiId || !env.VITE_API_BASE_URL)
  ? 'Cloud sign-in is not configured. Set the VITE_ variables described in frontend/.env.example and rebuild.' : '';
const scopes = [`api://${apiId}/Photos.ReadWrite`];
let instance;
let initialization;

async function client() {
  if (configurationError) throw new Error(configurationError);
  if (!instance) {
    instance = new PublicClientApplication({
      auth: { clientId, authority: `https://login.microsoftonline.com/${tenant}`, redirectUri: window.location.origin },
      cache: { cacheLocation: 'sessionStorage' },
    });
    initialization = instance.initialize();
  }
  await initialization;
  return instance;
}

export async function restoreAccount() {
  if (localMode) return { name: 'Local photographer', username: 'Development session' };
  const auth = await client();
  return auth.getAllAccounts()[0] || null;
}

export async function signIn() {
  const auth = await client();
  const response = await auth.loginPopup({ scopes });
  auth.setActiveAccount(response.account);
  return response.account;
}

export async function signOut() {
  const auth = await client();
  await auth.logoutPopup({ account: auth.getAllAccounts()[0], mainWindowRedirectUri: window.location.origin });
}

export async function accessToken() {
  if (localMode) return null;
  const auth = await client();
  const account = auth.getActiveAccount() || auth.getAllAccounts()[0];
  if (!account) throw new Error('Sign in to continue.');
  try {
    return (await auth.acquireTokenSilent({ scopes, account })).accessToken;
  } catch (error) {
    if (error instanceof InteractionRequiredAuthError) {
      throw new Error('Your session needs to be renewed. Sign out and sign in again.');
    }
    throw error;
  }
}
