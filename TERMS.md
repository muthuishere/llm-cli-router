# Terms of Use

llm-cli-router is experimental, self-hosted software. By running, copying or using it you accept these terms. If you do not agree, do not use it.

## What this is

llm-cli-router is a local gateway that forwards OpenAI-compatible requests to AI providers you configure, including local CLI and desktop apps you are already logged in to. It is not affiliated with or endorsed by OpenRouter, Anthropic, OpenAI, xAI, Google, Cognition (Devin), OpenCode or any other provider.

## Your provider accounts and subscriptions

- The CLI and desktop providers work with credentials you already hold: subscription logins or API keys for those services. Your use of each provider remains governed by that provider's own terms, acceptable-use policy, rate limits and billing rules.
- **Claude (Anthropic) is the clearest risk.** Anthropic's Claude Code legal and compliance page states that Anthropic "does not permit third-party developers to offer Claude.ai login into their own applications, or to route requests through Free, Pro, Max, or Ultra plan credentials on behalf of their users", forbids collecting, storing or intermediating Claude.ai credentials or session tokens, and reserves the right to enforce these restrictions "without prior notice" ([Claude Code legal and compliance](https://code.claude.com/docs/en/legal-and-compliance)). Routing a Claude subscription login through this gateway matches that restricted pattern. Connect Claude only if you accept that the account may be rate-limited, suspended or banned; otherwise use an Anthropic API key or leave Claude out of your config.
- Other providers have their own terms, and they are not identical. For example, OpenCode's terms prohibit making an account, API key, credentials or Credits available to a third party without written approval, and prohibit circumventing usage limits or restrictions. Other providers may restrict automated access, sharing or resale in similar or different words, and may change their terms. No provider has confirmed that this use is permitted; check the terms for every account you connect before using it here.
- You are solely responsible for checking the terms that apply to each account you connect, and for the consequences if you do not follow them. Those can include rate limiting, quota loss, account suspension, account termination or legal claims by the provider.
- If a provider's terms do not allow this kind of access, use an API key or plan that does, or leave that provider out of your config.
- This software does not hide, anonymise, share or bypass provider authentication, limits, quotas or billing. It sends your requests to the provider under the account you configured.

## Acceptable use

- Do not use this software to break the law, infringe anyone's rights or violate a provider's terms.
- Do not use it to resell or share subscription access unless the provider allows that.
- Do not use it to get around rate limits, usage quotas, payments or access controls.
- The gateway has one shared caller key and no usage limits, per-person keys, spending caps or audit log. You are responsible for who can reach it. Running it with `network: true`, or sharing the key or port, without HTTPS, access controls and spending limits is at your own risk.

## No warranty

The software is provided "as is" and "as available", without warranties of any kind, express or implied, including merchantability, fitness for a particular purpose and non-infringement. It is not guaranteed to work with any provider. Provider APIs, clients and terms change, and may break or block it at any time.

## Limitation of liability

To the fullest extent permitted by law, the authors and owners are not liable for any indirect, incidental, special, consequential or punitive damages, or for any loss of accounts, access, data, profits, goodwill or charges, arising from your use of or inability to use this software, even if advised such damages were possible.

## Indemnity

You will defend and indemnify the authors and owners against any claim, loss or expense, including reasonable legal fees, arising from your use of the software or your breach of these terms or of any provider's terms.

## Changes

These terms may change with the project. Continuing to use the software after a change means you accept the updated terms. Each provider's terms apply separately to your use of that provider.
