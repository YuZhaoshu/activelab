// Replace null and empty arrays with approved project content. See README.md.
export const project = {
  authors: [],
  affiliations: [],
  links: [],
  // Approximate viewing cues in seconds from the published PiperX recording.
  hero: {
    task: "hand-off-a-test-tube-and-place-it-in-another-rack",
    title: "Test tube transfer",
    description: "The camera follows a test tube from the right rack through a handoff between grippers to the left rack.",
    tracks: [
      { arm: "Camera arm", cues: [
        [0, 5.5, "Locate", "Turn toward the test tube in the right rack"],
        [5.5, 15, "Follow", "Follow the lifted tube and hold the handoff in view"],
        [15, 24.4, "Reframe", "Move the view to the receiving rack"],
      ] },
      { arm: "Left arm", cues: [
        [7.6, 14.8, "Receive", "Reach for the tube and take it from the right gripper"],
        [14.8, 23, "Insert", "Carry the tube to the left rack and insert it"],
      ] },
      { arm: "Right arm", cues: [
        [1, 5.5, "Grasp", "Close the right gripper around the tube"],
        [5.5, 14.8, "Pass", "Lift the tube and release it into the left gripper"],
      ] },
    ],
  },
  overview: null,
  taskDemos: {
    "pass-the-beaker-from-one-gripper-to-the-other": {
      featured: true,
      views: [{
        label: "Active camera",
        image: "./assets/media/beaker-handoff.jpg",
        alt: "Two robotic grippers are positioned around a glass beaker.",
      }],
    },
    "pour-the-water-from-the-graduated-cylinder-into-the-beaker": {
      views: [{
        label: "Active camera",
        image: "./assets/media/cylinder-pour.jpg",
        alt: "A gripper and glassware seen from above during a liquid-transfer demonstration.",
      }],
    },
    "stir-the-contents-of-the-beaker-with-a-glass-rod": {
      views: [{
        label: "Active camera",
        image: "./assets/media/glass-rod-stir.jpg",
        alt: "A glass rod is held next to a beaker containing liquid.",
      }],
    },
    "calcium-carbonate-precipitation": {
      featured: true,
      frames: [
        { label: "Pick up the dropping pipette", image: "./assets/media/calcium-carbonate-1.webp" },
        { label: "Draw up sodium carbonate solution", image: "./assets/media/calcium-carbonate-2.webp" },
        { label: "Add the solution to the calcium chloride tube", image: "./assets/media/calcium-carbonate-3.webp" },
        { label: "Return the dropper to the rack", image: "./assets/media/calcium-carbonate-4.webp" },
        { label: "Lift the test tube from the rack", image: "./assets/media/calcium-carbonate-5.webp" },
        { label: "Shake the tube and inspect the precipitate", image: "./assets/media/calcium-carbonate-6.webp" },
      ],
      credit: "Figure 1",
    },
    "transfer-liquid-and-return-the-test-tube-to-its-rack": {
      featured: true,
      steps: ["Retrieve the test tube", "Pour into the beaker", "Return the tube to the rack"],
    },
    "pour-from-a-graduated-cylinder-and-stir-with-a-glass-rod": {
      steps: ["Pour from the cylinder", "Put down the cylinder", "Pick up the glass rod and stir"],
    },
  },
  comparisons: [],
  skills: [],
  rollouts: [],
  protocol: null,
  results: null,
  bibtex: "",
};
