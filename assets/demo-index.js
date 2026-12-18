// PiperX uses device B when available. The bNNN suffix gives its merged episode index.
// Tasks 01, 03, 04, 05, 10 and 15 have only device A demonstrations. UMI is independent.
const recordings = [
  ["pick-up-the-nacl-from-the-bottom-layer-of-the-right-shelf", "01-piper", "01-umi"],
  ["pick-up-the-nacl-from-the-box-on-the-table", "02-piper-b032", "02-umi"],
  ["pick-up-the-beaker-from-the-middle-layer-of-the-right-shelf", "03-piper", "03-umi"],
  ["pick-up-the-evaporating-dish-from-the-box-on-the-table", "04-piper", "04-umi"],
  ["pick-up-the-graduated-cylinder-from-the-top-layer-of-the-right-shelf", "05-piper", "05-umi"],
  ["pick-up-the-test-tube-from-the-test-tube-rack", "06-piper-b047", "06-umi"],
  ["pick-up-the-test-tube-rack-from-the-top-layer-of-the-front-shelf", "07-piper-b027", "07-umi"],
  ["pick-up-the-wide-mouth-bottle-from-the-top-layer-of-the-front-shelf", "08-piper-b031", "08-umi"],
  ["place-the-nacl-from-the-bottom-layer-of-the-right-shelf-onto-the-electronic-scale", "09-piper-b015", "09-umi"],
  ["place-the-beaker-from-the-middle-layer-of-the-right-shelf-onto-the-electronic-scale", "10-piper", "10-umi"],
  ["place-the-beaker-from-the-table-onto-the-middle-layer-of-the-front-shelf", "11-piper-b032", "11-umi"],
  ["place-the-blue-screw-cap-reagent-bottle-from-the-middle-layer-of-the-front-shelf-onto-the-table", "12-piper-b030", "12-umi"],
  ["place-the-evaporating-dish-from-the-top-layer-of-the-front-shelf-into-the-box", "13-piper-b030", "13-umi"],
  ["place-the-graduated-cylinder-from-the-table-onto-the-middle-layer-of-the-right-shelf", "14-piper-b027", "14-umi"],
  ["place-the-graduated-cylinder-from-the-top-layer-of-the-right-shelf-onto-the-table", "15-piper", "15-umi"],
  ["place-the-test-tube-rack-from-the-middle-layer-of-the-front-shelf-onto-the-table", "16-piper-b036", "16-umi"],
  ["insert-the-dropping-pipette-into-the-conical-flask", "17-piper-b026", "17-umi"],
  ["insert-the-funnel-into-the-conical-flask", "18-piper-b037", "18-umi"],
  ["insert-the-funnel-into-the-graduated-cylinder", "19-piper-b035", "19-umi"],
  ["insert-the-glass-rod-into-the-test-tube", "20-piper-b025", "20-umi"],
  ["insert-the-test-tube-into-the-test-tube-rack", "21-piper-b049", "21-umi"],
  ["insert-the-test-tube-upside-down-into-the-test-tube-rack", "22-piper-b040", "22-umi"],
  ["open-the-cap-of-the-alcohol-lamp", "23-piper-b033", "23-umi"],
  ["open-the-cap-of-the-narrow-neck-pear-shaped-flask", "24-piper-b035", "24-umi"],
  ["open-the-crucible-lid", "25-piper-b026", "25-umi"],
  ["open-the-lid-of-the-measuring-cup", "26-piper-b025", "26-umi"],
  ["open-the-lid-of-the-weighing-bottle", "27-piper-b026", "27-umi"],
  ["open-the-lid-of-the-wide-mouth-bottle", "28-piper-b030", "28-umi"],
  ["pass-the-beaker-from-one-gripper-to-the-other", "29-piper-b038", "29-umi"],
  ["pass-the-glass-rod-from-one-gripper-to-the-other", "30-piper-b041", "30-umi"],
  ["pass-the-graduated-cylinder-from-one-gripper-to-the-other", "31-piper-b043", "31-umi"],
  ["pass-the-test-tube-from-one-gripper-to-the-other", "32-piper-b030", "32-umi"],
  ["pour-the-crude-salt-into-the-beaker", "33-piper-b040", "33-umi"],
  ["pour-the-crude-salt-into-the-evaporating-dish", "34-piper-b029", "34-umi"],
  ["pour-the-water-from-the-graduated-cylinder-into-the-beaker", "35-piper-b041", "35-umi"],
  ["pour-the-water-from-the-test-tube-into-the-beaker", "36-piper-b035", "36-umi"],
  ["scoop-nacl-from-the-crucible-with-a-spatula", "37-piper-b028", "37-umi"],
  ["scoop-nacl-from-the-evaporating-dish-with-a-spatula", "38-piper-b039", "38-umi"],
  ["stir-the-contents-of-the-beaker-with-a-glass-rod", "39-piper-b041", "39-umi"],
  ["stir-the-contents-of-the-evaporating-dish-with-a-glass-rod", "40-piper-b037", "40-umi"],
  ["set-the-beaker-on-the-table-and-place-the-salt-on-the-scale", "41-piper-b064", "41-umi"],
  ["transfer-liquid-and-return-the-test-tube-to-its-rack", "42-piper-b089", "42-umi"],
  ["retrieve-a-beaker-and-pour-liquid-into-it-from-a-test-tube", "43-piper-b090", "43-umi"],
  ["pour-from-a-graduated-cylinder-and-stir-with-a-glass-rod", "44-piper-b072", "44-umi"],
  ["pour-salt-into-an-evaporating-dish-and-return-the-salt-container", "45-piper-b055", "45-umi"],
  ["retrieve-the-weighing-bottle-and-open-its-lid", "46-piper-b069", "46-umi"],
  ["hand-off-a-test-tube-and-place-it-in-another-rack", "47-piper-b059", "47-umi"],
  ["return-the-beaker-and-graduated-cylinder-to-their-shelves", "48-piper-b059", "48-umi"],
  ["open-the-crucible-and-scoop-salt-with-a-spatula", "49-piper-b074", "49-umi"],
  ["hand-off-a-glass-rod-and-stir-the-contents-of-the-evaporating-dish", "50-piper-b082", "50-umi"],
  ["sodium-chloride-dissolution", "51-piper-b140"],
  ["calcium-carbonate-precipitation", "52-piper-b116"],
  ["fuchsin-diffusion", "53-piper-b136"],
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
