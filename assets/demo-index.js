// Each row points to one recorded episode per available embodiment.
const recordings = [
  ["pick-up-the-nacl-from-the-bottom-layer-of-the-right-shelf", "01-piper", "01-umi"],
  ["pick-up-the-nacl-from-the-box-on-the-table", "02-piper", "02-umi"],
  ["pick-up-the-beaker-from-the-middle-layer-of-the-right-shelf", "03-piper", "03-umi"],
  ["pick-up-the-evaporating-dish-from-the-box-on-the-table", "04-piper", "04-umi"],
  ["pick-up-the-graduated-cylinder-from-the-top-layer-of-the-right-shelf", "05-piper", "05-umi"],
  ["pick-up-the-test-tube-from-the-test-tube-rack", "06-piper", "06-umi"],
  ["pick-up-the-test-tube-rack-from-the-top-layer-of-the-front-shelf", "07-piper", "07-umi"],
  ["pick-up-the-wide-mouth-bottle-from-the-top-layer-of-the-front-shelf", "08-piper", "08-umi"],
  ["place-the-nacl-from-the-bottom-layer-of-the-right-shelf-onto-the-electronic-scale", "09-piper", "09-umi"],
  ["place-the-beaker-from-the-middle-layer-of-the-right-shelf-onto-the-electronic-scale", "10-piper", "10-umi"],
  ["place-the-beaker-from-the-table-onto-the-middle-layer-of-the-front-shelf", "11-piper", "11-umi"],
  ["place-the-blue-screw-cap-reagent-bottle-from-the-middle-layer-of-the-front-shelf-onto-the-table", "12-piper", "12-umi"],
  ["place-the-evaporating-dish-from-the-top-layer-of-the-front-shelf-into-the-box", "13-piper", "13-umi"],
  ["place-the-graduated-cylinder-from-the-table-onto-the-middle-layer-of-the-right-shelf", "14-piper", "14-umi"],
  ["place-the-graduated-cylinder-from-the-top-layer-of-the-right-shelf-onto-the-table", "15-piper", "15-umi"],
  ["place-the-test-tube-rack-from-the-middle-layer-of-the-front-shelf-onto-the-table", "16-piper", "16-umi"],
  ["insert-the-dropping-pipette-into-the-conical-flask", "17-piper", "17-umi"],
  ["insert-the-funnel-into-the-conical-flask", "18-piper", "18-umi"],
  ["insert-the-funnel-into-the-graduated-cylinder", "19-piper", "19-umi"],
  ["insert-the-glass-rod-into-the-test-tube", "20-piper", "20-umi"],
  ["insert-the-test-tube-into-the-test-tube-rack", "21-piper", "21-umi"],
  ["insert-the-test-tube-upside-down-into-the-test-tube-rack", "22-piper", "22-umi"],
  ["open-the-cap-of-the-alcohol-lamp", "23-piper", "23-umi"],
  ["open-the-cap-of-the-narrow-neck-pear-shaped-flask", "24-piper", "24-umi"],
  ["open-the-crucible-lid", "25-piper", "25-umi"],
  ["open-the-lid-of-the-measuring-cup", "26-piper", "26-umi"],
  ["open-the-lid-of-the-weighing-bottle", "27-piper", "27-umi"],
  ["open-the-lid-of-the-wide-mouth-bottle", "28-piper", "28-umi"],
  ["pass-the-beaker-from-one-gripper-to-the-other", "29-piper", "29-umi"],
  ["pass-the-glass-rod-from-one-gripper-to-the-other", "30-piper", "30-umi"],
  ["pass-the-graduated-cylinder-from-one-gripper-to-the-other", "31-piper", "31-umi"],
  ["pass-the-test-tube-from-one-gripper-to-the-other", "32-piper", "32-umi"],
  ["pour-the-crude-salt-into-the-beaker", "33-piper", "33-umi"],
  ["pour-the-crude-salt-into-the-evaporating-dish", "34-piper", "34-umi"],
  ["pour-the-water-from-the-graduated-cylinder-into-the-beaker", "35-piper", "35-umi"],
  ["pour-the-water-from-the-test-tube-into-the-beaker", "36-piper", "36-umi"],
  ["scoop-nacl-from-the-crucible-with-a-spatula", "37-piper", "37-umi"],
  ["scoop-nacl-from-the-evaporating-dish-with-a-spatula", "38-piper", "38-umi"],
  ["stir-the-contents-of-the-beaker-with-a-glass-rod", "39-piper", "39-umi"],
  ["stir-the-contents-of-the-evaporating-dish-with-a-glass-rod", "40-piper", "40-umi"],
  ["set-the-beaker-on-the-table-and-place-the-salt-on-the-scale", "41-piper", "41-umi"],
  ["transfer-liquid-and-return-the-test-tube-to-its-rack", "42-piper", "42-umi"],
  ["retrieve-a-beaker-and-pour-liquid-into-it-from-a-test-tube", "43-piper", "43-umi"],
  ["pour-from-a-graduated-cylinder-and-stir-with-a-glass-rod", "44-piper", "44-umi"],
  ["pour-salt-into-an-evaporating-dish-and-return-the-salt-container", "45-piper", "45-umi"],
  ["retrieve-the-weighing-bottle-and-open-its-lid", "46-piper", "46-umi"],
  ["hand-off-a-test-tube-and-place-it-in-another-rack", "47-piper", "47-umi"],
  ["return-the-beaker-and-graduated-cylinder-to-their-shelves", "48-piper", "48-umi"],
  ["open-the-crucible-and-scoop-salt-with-a-spatula", "49-piper", "49-umi"],
  ["hand-off-a-glass-rod-and-stir-the-contents-of-the-evaporating-dish", "50-piper", "50-umi"],
  ["sodium-chloride-dissolution", "51-piper"],
  ["calcium-carbonate-precipitation", "52-piper"],
  ["fuchsin-diffusion", "53-piper"],
];

function recording(label, basename) {
  const directory = "./assets/media/demos/" + basename;
  return {
    label,
    views: [
      {
        label: "Three views",
        src: directory + ".mp4",
        poster: directory + ".webp",
        caption: "Head on the left, left wrist at top right, right wrist at bottom right.",
      },
      { label: "Head", src: directory + "-head.mp4" },
      { label: "Left wrist", src: directory + "-left.mp4" },
      { label: "Right wrist", src: directory + "-right.mp4" },
    ],
  };
}

export const demoIndex = Object.fromEntries(recordings.map(([id, piper, umi]) => {
  const embodiments = [recording("PiperX robot", piper)];
  if (umi) embodiments.push(recording("Handheld UMI", umi));
  return [id, { embodiments }];
}));
