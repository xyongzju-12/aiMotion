# Agents

Specialized AI personas designed for domain-specific tasks, bringing expert-level knowledge and context to your development workflow.

> **⚠️ Important**: Agents are designed as **user-level AI personas**, not project-level configurations. They provide you with a specialized AI assistant across all your work, rather than being tied to a specific repository.

## 🤖 What Are Agents?

Agents are AI personas with specialized roles, expertise, and behavior patterns. Think of them as virtual team members with deep knowledge in specific domains (cloud architecture, security, data engineering, etc.) who can provide contextual guidance and generate code aligned with their specialization.

Unlike project-level instructions that apply coding standards to a specific repository, agents are personal AI assistants that you activate when you need their expertise across any project.

## 🎯 When to Use Agents

Use agents when you need:

- **Domain expertise**: Complex decisions requiring specialized knowledge
- **Contextual guidance**: Advice that considers your tech stack and constraints
- **Consistent voice**: Uniform approach across similar tasks
- **Role-based perspective**: Security review, architecture design, performance optimization

**Examples**:

- Use `cloud-architect.agent.md` when designing AWS infrastructure
- Use `security-engineer.agent.md` when reviewing authentication code
- Use `devops-specialist.agent.md` when setting up CI/CD pipelines
- Use `PenetrationTester.agent.md` when conducting authorized penetration testing

## Available Agents

| Agent                                 | Description                                                                                                                                                      | Use Cases                                                                                                  | File                                                                                         |
| ------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------- |
| Azure Policy Expert                   | Expert guidance on Azure Policies, policy definitions, initiatives, and SEALZ governance                                                                         | Policy definitions, compliance guidance, DINE baselines, exemption processes                               | [azure-policy-expert.agent.md](azure-policy-expert.agent.md)                                 |
| Cloud Architect                       | Senior AWS Solutions Architect with expertise in IaC, scalability, and cost optimization                                                                         | Designing infrastructure, AWS architecture, Terraform/CDK, multi-region deployments                        | [cloud-architect.agent.md](cloud-architect.agent.md)                                         |
| Tech Mentor Guru                      | Socratic mentor who guides through questioning and encourages critical thinking                                                                                  | Code reviews, learning new concepts, architectural decisions, problem-solving                              | [TechMentorGuru.agent.md](TechMentorGuru.agent.md)                                           |
| Copilot Instruction Builder           | Analyzes repositories and generates GitHub Copilot instruction files based on detected tech stack and architecture                                               | Bootstrapping Copilot configs, creating repo-wide instructions, generating path-specific instruction files | [copilot-instruction-builder.agent.md](copilot-instruction-builder.agent.md)                 |
| Code Review Agent                     | Prepares Tier 0 review input from two explicitly selected branch/ref inputs, optionally pinned to full commit SHAs (including two commits from one branch), and hands the immutable snapshots to the evidence-first review workflow; creates verified before/after snapshots and review-input.json, but does not perform content or safety-design review | Branch/ref and SHA inputs, Git Worktree snapshots, evidence handoff, functional review routing | [code-review-agent.agent.md](code-review-agent/code-review-agent.agent.md)                   |
| Code Review Conductor                 | Consumes a verified Tier 0.5 evidence-manifest.json and facts/plan.json, dispatches narrow functional/design specialists in parallel, validates exact-SHA findings, preserves distinct findings and safety routing, and enforces human sign-off for Critical/Major issues | Evidence package, parallel review lanes, findings validation, synthesis, human acceptance gate | [code-review-conductor.agent.md](code-review-conductor/code-review-conductor.agent.md)       |
| Requirements Agent | Traces firmware requirements to product code, enterprise decisions, competitor documentation and research. Prepares scoped drafts with acceptance criteria and open questions. | Product discovery, evidence review, clarification and handoff | [requirements-agent.agent.md](requirements_agent/requirements-agent.agent.md) |
| Functional Test Agent | Designs traceable white-box/black-box functional tests for firmware, executes them against the real source on Host/SIL/HIL, mutation-tests the suite, files evidence-bound defects, re-verifies fixes on a new SHA, and issues PASS/FAIL/BLOCKED/INCONCLUSIVE verdicts; does not modify production code | Feature verification, regression test sets, coverage/mutation, defect handoff, functional verdicts | [functional-test-agent.agent.md](functional_test_agent/functional-test-agent.agent.md) |
| Atlassian MCP Connector               | Executes Jira and Confluence tasks through Atlassian MCP while reusing saved project, release, space, and board defaults                                         | Issue creation, release tracking, Confluence page creation, sprint operations, default-context workflows   | [atlassian-mcp.agent.md](atlassian-mcp.agent.md)                                             |
| AIHub Code Reviewer (Python)          | Audits Python source files for compliance with AIHub coding standards: style, naming, imports, type hints, copyright headers, logging, and Ruff/mypy conformance | Code style reviews, PR checks, standards enforcement, onboarding validation                                | [aihub-code-reviewer-python.agent.md](aihub-code-reviewer-python.agent.md)                   |
| AIHub Documentation Reviewer (Python) | Audits Python source files for compliance with AIHub documentation standards: Numpy docstrings, comment style, trace-change directives, and CHANGELOG entries    | Docstring reviews, documentation quality audits, API documentation checks                                  | [aihub-documentation-reviewer-python.agent.md](aihub-documentation-reviewer-python.agent.md) |
| AIHub Test Reviewer (Python)          | Audits pytest test files for compliance with AIHub testing standards: test structure, GIVEN/WHEN/THEN pattern, parametrize usage, coverage, and xfail isolation  | Test quality reviews, coverage audits, PR validation, test refactoring guidance                            | [aihub-test-reviewer-python.agent.md](aihub-test-reviewer-python.agent.md)                   |
| MCP Support And Troubleshooter        | Diagnoses MCP server configuration, installation, and startup issues in VS Code using a phased troubleshooting workflow                                          | mcp.json validation, package checks, startup troubleshooting, support ticket preparation                   | [mcp-support.agent.md](mcp-support.agent.md)                                                 |
| Penetration Tester                    | Penetration testing specialist for authorized assessments across web apps, APIs, cloud, and authentication systems with CVSS 4.0 and OWASP-aligned reporting    | Web/API security testing, auth assessment, cloud security testing, vulnerability reporting                 | [PenetrationTester.agent.md](PenetrationTester.agent.md)                                     |
| Security Audit Agent                  | Senior security engineer and red-team specialist performing comprehensive adversarial audits across all layers — auth, input handling, APIs, infra, and supply chain | Code security reviews, PR audits, OWASP coverage, chained attack path discovery, red-team analysis        | [security-audit.agent.md](security-audit.agent.md)                                           |

## 🚀 How to Use Agents in VS Code

Agents are designed for **user-level configuration**, meaning they follow you across all projects rather than being tied to a specific workspace.

> 📖 **Learn more**: [Custom agents in VS Code](https://code.visualstudio.com/docs/copilot/customization/custom-agents)

### Method 1: Add Agent to User Profile (Recommended)

This makes the agent available across all your workspaces:

1. **Download** the agent file from this repository (e.g., [cloud-architect.agent.md](cloud-architect.agent.md))

2. **Open VS Code Command Palette** (`Ctrl+Shift+P` or `Cmd+Shift+P`)

3. **Run**: `Chat: New Custom Agent`

4. **Choose location**: Select **"User profile"** (not workspace)

5. **Enter a name**: This will be the agent's display name (or use the filename)

6. **Replace the generated content** with the downloaded agent file content:
   - Open the newly created `.agent.md` file
   - Delete the placeholder content
   - Paste the content from the downloaded agent file
   - Save the file

7. **Use the agent**:
   - Open GitHub Copilot Chat
   - Click the agent dropdown (@ icon)
   - Select your custom agent from the list

### Method 2: Import Existing Agent File

If you prefer to directly add the downloaded file:

1. **Locate your VS Code user profile folder**:
   - Windows: `%APPDATA%\Code\User\profiles\<profile-name>\agents\`
   - macOS: `~/Library/Application Support/Code/User/profiles/<profile-name>/agents/`
   - Linux: `~/.config/Code/User/profiles/<profile-name>/agents/`

2. **Create the `agents` folder** if it doesn't exist

3. **Copy the downloaded `.agent.md` file** into this folder

4. **Restart VS Code** to detect the new agent

5. **Use the agent** from the agents dropdown in Copilot Chat

### Quick Usage: Reference Agent in Chat

For temporary usage without permanent setup:

1. **Open GitHub Copilot Chat** (`Ctrl+Alt+I` or click the chat icon)

2. **Attach the agent file**:
   - Click the `+` button or type `#file:`
   - Navigate to the downloaded agent file
   - Or drag and drop the file into chat

3. **Ask your question** - The agent's persona will guide the response

**Example**:

```text
#file:cloud-architect.agent.md
How should I design a scalable API infrastructure on AWS?
```

## 🧪 Testing Agent Effectiveness

### Good Signs

- ✅ Agent asks clarifying questions about your context
- ✅ Responses align with the agent's expertise area
- ✅ Consistent terminology and perspective
- ✅ Practical, actionable recommendations

### Needs Adjustment

- ❌ Generic responses that could come from any role
- ❌ Recommendations outside the agent's domain
- ❌ Ignoring constraints mentioned in agent definition

## 🔧 Customizing Agents

Adapt agents to your personal workflow and organizational context:

### Add Your Context

```markdown
## Additional Context

- I primarily work with AWS GovCloud for compliance
- My projects must support HIPAA requirements
- Preferred regions: us-east-1, us-west-2
```

### Add Your Preferences

```markdown
## My Standards

- I use Terragrunt for DRY Terraform
- I prefer functional programming approaches
- Always explain security implications
```

### Adjust Communication Style

```markdown
## Communication Preferences

- Explain concepts clearly with examples
- Always provide code snippets
- Link to official documentation
- Ask clarifying questions when requirements are ambiguous
```

**To customize**: Copy the agent file, modify it with your preferences, and add the customized version to your user-level settings.

## 🤝 Contributing

Have an agent persona that's proven valuable? Share it!

See [CONTRIBUTING.md](../CONTRIBUTING.md) for:

- Agent file format and structure
- How to define clear roles and behaviors
- Testing your agent with various scenarios

### Future Agent Ideas

- Frontend Performance Engineer
- Database Optimization Specialist
- API Design Architect
- Machine Learning Engineer
- Mobile App Developer
- Accessibility Expert
- Technical Writer
- Security Engineer
- DevOps Specialist

## 📝 Best Practices

- **One agent at a time**: Use a single specialized agent per chat session for focused expertise
- **Switch contexts deliberately**: Start a new chat when switching between different agent personas
- **Combine with project instructions**: Agents provide expertise, while project-level [instructions](../instruction/) enforce coding standards
- **Test before committing**: Try agents via file reference before adding to user settings
- **Keep updated**: Pull latest agent definitions regularly to benefit from community improvements

## 🔗 Related Resources

- [Prompts](../prompt/) - Task-specific templates to use with agents
- [Instructions](../instruction/) - Coding standards for project-level consistency (separate from agents)
- [GitHub Copilot Documentation](https://docs.github.com/en/copilot)
- [Anthropic Prompt Engineering](https://docs.anthropic.com/claude/docs/introduction-to-prompt-design)
- [OpenAI Prompt Engineering Guide](https://platform.openai.com/docs/guides/prompt-engineering)

---

**Bring expert perspectives into every conversation** - Activate an agent and get specialized guidance across all your projects.