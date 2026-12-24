// 三個時段的光線設定。sun 是太陽（或月亮）在模型座標的方向：x 沿中正路往東、z 往馬路對面為負。
export const TIMES = {
  day: {
    sun: [-0.62, 0.86, -0.5], sunColor: '#fff0d8', sunPower: 3.6,
    top: '#5f93c4', mid: '#b4cfe2', low: '#d5e0e4', ambient: 0.7, exposure: 0.92,
    lamps: 0, windows: 0, signs: 0.02, bloom: 0.08,
  },
  dusk: {
    sun: [-0.9, 0.27, -0.42], sunColor: '#ff9d55', sunPower: 3.3,
    top: '#46568c', mid: '#d99a86', low: '#ffc98a', ambient: 0.5, exposure: 0.95,
    lamps: 0.35, windows: 0.75, signs: 0.45, bloom: 0.3,
  },
  night: {
    sun: [-0.5, 0.75, -0.62], sunColor: '#8fa9e8', sunPower: 1.15,
    top: '#070b1c', mid: '#141d3a', low: '#2b3152', ambient: 1.9, exposure: 1.1,
    lamps: 1, windows: 1.15, signs: 1.15, bloom: 0.34,
  },
};
