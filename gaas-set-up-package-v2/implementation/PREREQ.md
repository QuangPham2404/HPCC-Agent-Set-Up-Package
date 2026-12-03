# Prerequisites — SSH and GitHub access

Complete this guide yourself **before** running `SET-UP` (see [README.md](README.md)).
These are reusable connections, not per-project onboarding steps. You only
need to configure a connection that does not already work.

| Connection | Why it is needed |
| --- | --- |
| Local computer → GAAS | Run approved cluster commands from your local agent. |
| Local computer → GitHub | Clone, commit and push research code through Git. |
| GAAS → GitHub | Clone and pull the same approved repository on GAAS. |

### Readiness checklist

- [ ] My local computer can access GAAS using a key-based SSH alias.
- [ ] My local computer has working GitHub authentication.
- [ ] GAAS can read my approved GitHub repository (SSH recommended; public
  repositories may use anonymous HTTPS).

Check each connection using the steps below. If it already works, skip key
creation and configuration for that connection. For a new empty repository,
confirm GitHub authentication now and verify the branch during SET-UP after
its approved first push.

SSH is the recommended standard for all three connections. Public GitHub
repositories can also be read anonymously over HTTPS on GAAS; private
repositories require approved authentication. Existing working Git HTTPS
authentication is also supported. Git access does not itself authorize
publishing research code: confirm the repository and its visibility are
permitted by your project and institutional rules.

**You, not the agent, manage authentication.** Run these commands in your own
terminal, approve host keys only after checking trusted fingerprints, and
handle any password, MFA or key-unlocking prompt yourself. Never copy private
keys between machines, overwrite existing keys, put secrets in a repository,
or give your coding agent access to authentication files. GAAS-side GitHub
credentials must be expressly permitted by HPCC and the repository owner
before you create or enroll a key there; this guide does not grant that
permission. Use the least privilege needed.

Use the same local environment as your agent (native Windows PowerShell,
WSL, Linux or macOS). Windows and WSL have separate SSH environments. Check
that OpenSSH and Git are installed using `ssh -V` and `git --version`. Values
such as YOUR_GAAS_USER, GAAS_HOST, OWNER and REPOSITORY below are placeholders:
replace them with your actual approved values.

## 1. Local computer → GAAS

### Step 1 — Check existing access

If you already have a key-based alias such as `gaas`, try this from your local
terminal after completing any required VPN and trusted host-key setup:

```bash
ssh -o BatchMode=yes -o PreferredAuthentications=publickey -o StrictHostKeyChecking=yes gaas "id -un; hostname -f"
```

A successful check prints your username and the approved login hostname,
for example (illustrative values):

```text
researcher01
login.example.edu
```

If they match your expected GAAS identity and there is no prompt, skip to
Section 2. If it fails, resolve connectivity or host trust
first; do not assume you need a new key.

### Step 2 — Select or generate a local key

In your own local terminal, check for existing keys:

```bash
ls ~/.ssh
```

This also works in PowerShell. If the folder is absent, there may be no local
key yet. Reuse an appropriate existing key if you have one. Otherwise,
generate a dedicated key using the commands for your own environment below.
First confirm that neither the example private-key filename nor its `.pub`
file already exists. If either exists, choose a different unused name.

**Windows (PowerShell):**

```powershell
New-Item -ItemType Directory -Force "$env:USERPROFILE\.ssh" | Out-Null
ssh-keygen -t ed25519 -f "$env:USERPROFILE\.ssh\id_ed25519_gaas"
```

**WSL / Linux / macOS:**

```bash
mkdir -p ~/.ssh
ssh-keygen -t ed25519 -f ~/.ssh/id_ed25519_gaas
```

Never confirm an overwrite. Use a passphrase and an approved key-unlocking
mechanism as appropriate. The file with the `.pub` suffix is the public key;
the file without it is private. If you reuse a key or choose a different
filename, replace `id_ed25519_gaas` with that name in every subsequent command.

### Step 3 — Register only the public key on GAAS

If your local OpenSSH installation includes `ssh-copy-id`, run:

```bash
ssh-copy-id -i ~/.ssh/id_ed25519_gaas.pub YOUR_GAAS_USER@GAAS_HOST
```

Complete the site's required login steps yourself. Verify the GAAS host-key
fingerprint with HPCC before accepting it.

If `ssh-copy-id` is unavailable (common in native Windows), display the public
key in your own local terminal:

**Windows (PowerShell):**

```powershell
Get-Content "$env:USERPROFILE\.ssh\id_ed25519_gaas.pub"
```

**WSL / Linux / macOS:**

```bash
cat ~/.ssh/id_ed25519_gaas.pub
```

Copy the single public-key line. Sign in to GAAS using your approved manual
login method. Follow the HPCC-approved procedure for public-key enrollment.
If the site permits direct enrollment in your own `authorized_keys`, use an
editor on GAAS to append that line without removing existing entries:

```bash
mkdir -p ~/.ssh
chmod 700 ~/.ssh
nano ~/.ssh/authorized_keys
chmod 600 ~/.ssh/authorized_keys
```

Save and close the editor before running the last command. Do not change
permissions on unrelated files. If your account uses a managed key enrollment
procedure, use that instead.

### Step 4 — Create and verify your SSH alias

Edit your local OpenSSH configuration, preserving all existing entries.
On Windows, open `$env:USERPROFILE\.ssh\config` (no file extension) in your
preferred text editor; on WSL/Linux/macOS use `~/.ssh/config`. Create the
file if it is absent. Add a non-conflicting entry:

```sshconfig
Host gaas
    HostName GAAS_HOST
    User YOUR_GAAS_USER
    IdentityFile ~/.ssh/id_ed25519_gaas
```

Try `ssh gaas` manually, then exit back to your local terminal. Repeat the
non-interactive command from Step 1. The result must match your expected
GAAS username and approved hostname. If it asks for credentials or fails,
complete any required key unlocking or resolve the problem yourself before
continuing.

## 2. Local computer → GitHub

### Step 1 — Check existing access

In your local terminal:

```bash
ssh -T git@github.com
```

For a first connection, compare the displayed host-key fingerprint with
[GitHub's official fingerprints](https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/githubs-ssh-key-fingerprints)
before accepting it. If GitHub greets your expected account and says shell
access is unavailable, authentication succeeded (exit status 1 is normal).
A successful greeting looks like this:

```text
Hi YOUR_GITHUB_USERNAME! You've successfully authenticated, but GitHub does not provide shell access.
```

If this is the correct account, skip Step 2 and continue with Step 3.

### Step 2 — Prepare a local GitHub key if needed

Reuse an appropriate existing local key or generate a separate ED25519 key.
Check that the example filename and its `.pub` file do not exist first;
choose an unused name if either exists.

**Windows (PowerShell):**

```powershell
New-Item -ItemType Directory -Force "$env:USERPROFILE\.ssh" | Out-Null
ssh-keygen -t ed25519 -C "local-github" -f "$env:USERPROFILE\.ssh\id_ed25519_github"
```

**WSL / Linux / macOS:**

```bash
mkdir -p ~/.ssh
ssh-keygen -t ed25519 -C "local-github" -f ~/.ssh/id_ed25519_github
```

Never overwrite an existing key. If you reuse a key or select another
filename, substitute that name throughout this section. Copy only its
public key:

Windows PowerShell:

```powershell
Get-Content "$env:USERPROFILE\.ssh\id_ed25519_github.pub"
```

WSL/Linux/macOS:

```bash
cat ~/.ssh/id_ed25519_github.pub
```

In your browser, open [GitHub → Settings → SSH and GPG keys](https://github.com/settings/keys).
Select **New SSH key**, choose **Authentication Key**, paste the public key,
give it a descriptive title and save. Complete GitHub's authentication
prompts yourself. If your organization requires SSO authorization, complete
its approved procedure.

To use the dedicated filename above, add or carefully update the existing
`github.com` entry in your local SSH configuration:

```sshconfig
Host github.com
    HostName github.com
    User git
    IdentityFile ~/.ssh/id_ed25519_github
    IdentitiesOnly yes
```

Adjust the filename to match your key. Do not replace existing working
account-routing configuration. If you use multiple GitHub identities,
resolve the appropriate key selection yourself.

### Step 3 — Verify non-interactive access

```bash
ssh -o BatchMode=yes -o StrictHostKeyChecking=yes -T git@github.com
```

Expect the same account greeting. If you chose a passphrase, use a
user-managed SSH agent or approved key-unlocking mechanism in the actual
runtime. See [GitHub's SSH key and ssh-agent instructions](https://docs.github.com/en/authentication/connecting-to-github-with-ssh/generating-a-new-ssh-key-and-adding-it-to-the-ssh-agent)
for your OS. Do not remove key protection to work around a prompt.

For an existing approved repository, check the Git path too:

```bash
git -c core.sshCommand="ssh -o BatchMode=yes -o StrictHostKeyChecking=yes" ls-remote --exit-code git@github.com:OWNER/REPOSITORY.git refs/heads/main
```

Replace `main` with the actual branch. Expect a commit hash and branch ref
without a prompt, for example:

```text
0123456789abcdef0123456789abcdef01234567    refs/heads/main
```
 This tests read access, not permission to push. Ensure
your Git and OpenSSH clients use the intended key; cancel any interactive
prompt and resolve it personally. A new empty repository has no branch to
test yet; test it after the approved initial commit and push during SET-UP.

## 3. GAAS → GitHub

This connection is prepared **on GAAS**, not on your local computer. Use a
human-operated SSH session:

```bash
ssh gaas
```

### Step 1 — Check existing access

On GAAS:

```bash
ssh -T git@github.com
```

Verify the GitHub host fingerprint as in Section 2. If the expected account
(or approved repository deploy key) is greeted, reuse it only if its use
complies with HPCC and repository policy; skip Step 2 and verify repository
access in Step 3. The account greeting is like the example in Section 2;
a deploy key may identify the repository instead. For public repositories
anonymous HTTPS is sufficient; you do not need to create a GAAS key solely
for those repositories.

### Step 2 — Set up approved GitHub authentication if needed

**Confirm HPCC and repository-owner approval first.** Prefer a dedicated
read-only deploy key for GAAS when repository-scoped access is appropriate.
An account-level key provides reusable access across repositories, but
inherits the account's Git permissions and is acceptable only if explicitly
approved for GAAS. If neither method is approved, stop and ask HPCC; do not
copy your laptop's private key, enable agent forwarding, or place tokens on
GAAS as a workaround.

If authorized, generate a dedicated key **on GAAS**. First check that neither
`id_ed25519_github_gaas` nor its `.pub` file exists in your GAAS `.ssh`
directory. Choose a different unused name if needed, and use it throughout
this section.

```bash
mkdir -p ~/.ssh
ssh-keygen -t ed25519 -C "gaas-github" -f ~/.ssh/id_ed25519_github_gaas
```

Never overwrite an existing key. Follow the site's key protection and
storage requirements. Display only the public key:

```bash
cat ~/.ssh/id_ed25519_github_gaas.pub
```

In your own browser, enroll that public key using the approved option:

- **Read-only deploy key:** repository **Settings → Deploy keys → Add deploy
  key**, paste the public key and leave **Allow write access** unchecked.
  Repository administrator access is needed; see [GitHub's deploy-key guide](https://docs.github.com/en/authentication/connecting-to-github-with-ssh/managing-deploy-keys).
- **Account-level key (only if expressly permitted):** follow Section 2's
  GitHub account key registration steps using the GAAS public key instead.

The private key stays in the protected GAAS account and is never copied to
your local machine, shared project folders or the agent. Select the key in
your GAAS OpenSSH configuration yourself, preserving existing entries:

```sshconfig
Host github.com
    HostName github.com
    User git
    IdentityFile ~/.ssh/id_ed25519_github_gaas
    IdentitiesOnly yes
```

This example is for one selected GitHub identity. If you use multiple
repository-specific deploy keys or identities, ask HPCC for an approved
key-selection arrangement that preserves the canonical GitHub repository
URL; do not overwrite existing working configuration.

### Step 3 — Verify from GAAS

```bash
ssh -o BatchMode=yes -o StrictHostKeyChecking=yes -T git@github.com
```

Check the expected greeting, then test the actual approved repository and
branch using the `git ls-remote` command in Section 2. For an anonymous
public HTTPS remote, use its approved HTTPS URL instead.

The Git check must work without interactive prompts in a fresh GAAS SSH
session **without forwarded authentication**. A key unlocked only in an
interactive GAAS session may not be available when the agent connects.
If this occurs, ask HPCC for an approved non-interactive authentication
arrangement; do not remove key protection or bypass the software's checks.

Run `exit` when you are done to return to your local terminal.

## Ready for SET-UP and future projects

Once the relevant connections work, return to [README.md](README.md) and
start `SET-UP`. Use GitHub's SSH clone URL
(`git@github.com:OWNER/REPOSITORY.git`) for SSH-based access. Existing
approved, working remotes need not be changed merely to use this package.

For future projects, reuse your working GAAS alias and GitHub authentication.
Confirm the new repository is authorized and accessible from both sides;
deploy keys are repository-specific. The setup software checks access
independently for each project. If a key is lost, rotated or no longer
authorized, resolve that connection yourself before retrying onboarding.
