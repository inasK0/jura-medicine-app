# Jur'a (جرعة): a medicine app for two phones

UX/UI design and 3D visuals for an Arabic app shared by a mother and her son. She sees the pill box she already uses. He sees that the morning dose was taken.

![Jur'a](screens/Cover.png)

## The problem

Many reminder apps are lists of medicine names. A parent who takes four medicines knows them as "the red one for blood pressure", and keeps them in a plastic box with a lid for each part of the day. So the app is that box, with the same pills in the same places.

![Every screen](screens/Overview.png)

## Her phone

| Today | Week | Medicine | Missed dose |
| --- | --- | --- | --- |
| ![](screens/Today.png) | ![](screens/Week.png) | ![](screens/Medicine.png) | ![](screens/Missed.png) |

- **Today** opens one compartment and has one main button: "I took it".
- **Week** is the whole box from above. A pill that is still there is a missed dose.
- **Missed dose** shows what her pharmacist wrote. The app never gives medical advice of its own.

## His phone

| Family | Add a medicine |
| --- | --- |
| ![](screens/Family.png) | ![](screens/Add.png) |

He chooses the shape of the pill and the name she uses for it. He gets an alert only when a pill is still in the box.

![One dose, two phones](screens/Flow.png)

## Design system

![Type, buttons, pills and colours](screens/System.png)

## Decisions

- **Shape and colour together.** Each medicine has its own shape too, so nobody depends on colour alone.
- **Buttons 82 points high.** They are easier to press with a shaking hand, and they look like capsules.
- **Large Arabic text, right to left from the start.** The smallest text on her screens is 16 points.
- **The room gets darker when a dose is missed.** The screen looks different before a word is read.

## Files

- `index.html` is the canvas with every frame. Open it in a browser.
- `art/pillbox.py` models the box and the pills in Blender and renders the pictures.
- `shoot.mjs` saves the frames to `screens/`.

```bash
npm install playwright
npx playwright install chromium
node shoot.mjs
```

## Good to know

This is a design concept. The people and the medicines are made up, it is not a medical product, and it has not been tested with users yet.
