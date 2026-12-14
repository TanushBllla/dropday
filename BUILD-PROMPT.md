# Build DropDay

Build a working first version of DropDay for Arbiter Hacks V1’s Rethinking Waste track. This is my first website. I want a real machine-learning feature I can explain to judges, a demo I can run on my Mac, and a project I can improve over the next month.

Inspect this folder, give me a short plan, then implement and test in this session. Start with one complete flow: enter “dead Chromebook,” confirm laptop, and see a verified drop-off location. Then expand to the mixed-item trip planner.

## Product

DropDay helps Chesterfield Township, NJ residents turn a pile of items into a disposal plan. A user types descriptions in their own words, one per line:

```text
a dead Chromebook
the plastic bags my groceries came in
half a can of paint
```

Suggest an item for each line and let the user correct it. Ask what kind of paint it is before routing it. After confirmation, group items by facility and show opening hours, public addresses, directions links, and official sources. If sites share an opening window, show it. Let the whole planner work by manual selection too.

## Stack and skills

Use Python, scikit-learn, Gradio Blocks, CSV/JSON, and Python’s built-in csv and unittest modules. Keep it one app. No accounts, database, TypeScript frontend, paid AI API, or GPU required.

Use these bundled skills when relevant. Load only the guidance you need for the current step:

- `ponytail`: Build the smallest complete version. Keep the requested model evaluation, confirmed item flow, verified rules, tests, and documentation.
- `python-pro`: Write readable Python. Keep model, disposal logic, and UI easy to understand.
- `huggingface-gradio`: Build the input, confirmation, and results flow.
- `frontend-design`: Make the UI readable on a phone and easy for a judge to try.
- `test-master`: Cover model inputs, disposal rules, and opening windows.
- `webapp-testing`: Verify the running app in a browser if available.
- `code-documenter`: Write the macOS setup guide and explain training, evaluation, and limitations.
- `graphify`: Use focused graph queries if a graph and runtime are already available. For this first small build, defer indexing. Use graph results to locate code and verify the source before editing.

If a skill is unavailable, continue with official docs. The skills are development guidance, not dependencies. Don’t install extra skills or change my Claude settings.

## Train and evaluate the model

Train a supervised text classifier with a scikit-learn pipeline: TF-IDF features and logistic regression. Start with roughly 8–10 categories whose disposal rules you can verify. Put labeled training examples in a CSV with varied everyday phrasing and some typos. Clearly label examples you author as starter data; don’t claim they came from volunteers.

Keep a separate test set with fresh phrasing and no near-duplicate training examples. Compare the classifier against a simple keyword or alias lookup on the same examples. Report the number of examples, correct matches for each approach, and actual failure examples. Test ambiguous and unsupported inputs separately and report when the app asks for clarification or manual selection. Don’t tune on the final test set or invent results.

Every model suggestion is editable. The model never supplies disposal instructions. Confirm item identity and any required details before consulting the rules. If an item can’t be matched or isn’t supported, provide a clear fallback instead of guessing where it goes.

## Verify the local rules

Start with the Chesterfield Township recycling depot and Burlington County’s household hazardous waste facility. Check these sources for accepted items, addresses, hours, and restrictions:

- [Arbiter rules](https://arbiter-hacks-v1.devpost.com/rules)
- [Chesterfield recycling guide](https://www.burlingtoncountynj.gov/DocumentCenter/View/6913/Chesterfield_2026-27?bidId=)
- [County hazardous waste facility](https://www.burlingtoncountynj.gov/346/Hazardous-Waste)
- [County accepted hazardous waste items](https://www.burlingtoncountynj.gov/358/Acceptable-Items)

Store the rules separately from the model, with source links and actual last-checked dates. Flag conflicting or unavailable rules for verification. Use only the township and public facility addresses; don’t ask for or store anyone’s home address.

Show a shared opening window when the published hours overlap. Label regular hours as regular hours, and don’t promise a specific holiday date unless verified. If there’s no overlap, show separate options.

## Prepare the hackathon demo

- **Impact:** Include a short protocol for volunteers to find correct stops and hours using the official pages versus DropDay. Measure time and correctness; leave results blank until I run it.
- **Technical execution:** Include a reproducible model evaluation and a real example where the app asks for clarification.
- **Feasibility:** Show real facilities, source links, and last-checked dates.
- **Presentation:** Write a 2–3 minute demo script from messy descriptions to a confirmed trip plan.

## Definition of done

Leave a locally runnable app, dependency file, training and test data, evaluation command, focused tests, and a beginner README with exact macOS setup commands. Test the normal three-item flow, ambiguous paint, an unsupported item, and hours that don’t overlap. Launch the app and verify the browser flow if possible.

Create a short `PROGRESS.md` with what works, what was tested, and the next useful step so I can resume from the same folder later. Don’t publish, deploy, or push. In the final reply, give me the run command, one input to try, the measured ML result, what you verified, and what to improve next.
