(() => {
  function render(host, route, band, context, prefs, persist) {
    const {pace, remaining, bandXP} = context;
    const defaults = band.budget;
    const fields = [
      ['rest', 'Remaining rested bonus XP', 0], ['kills', 'Dungeon kill XP before rest', defaults.kills],
      ['quests', 'Eligible first-clear quest XP', defaults.quests], ['inside', 'Minutes fighting inside', defaults.inside],
      ['travel', 'Travel, hand-ins, exit and onward travel (min)', defaults.travel],
      ['recovery', 'Recovery, deaths and repairs (min)', 0], ['recruit', 'Productive recruitment (min)', 0],
      ['earned', 'XP earned while recruiting', 0], ['clock', 'Minutes to logout', 60],
      ['soloRate', 'Local grind XP/hour before rest', Math.round(pace)],
      ['questRate', 'Local quest circuit XP/hour before rest', Math.round(pace)],
      ['killShare', 'Kill share of quest circuit XP (%)', 50], ['resets', 'Entries to this dungeon in the rolling hour', 0]
    ];
    const saved = prefs.budgets?.[band.level] || {};
    const inputs = fields.map(([key,label,initial]) => {
      const value = Number.isFinite(saved[key]) ? saved[key] : initial;
      return `<label>${label}<input type="number" min="0" ${key === 'killShare' ? 'max="100"' : ''} step="any" name="${key}" value="${value}" required></label>`;
    }).join('');
    host.innerHTML = `<details><summary>Elapsed time and dungeon decision</summary>
      <p>${band.comparison} ${defaults.note}</p>
      <p>Illustrative inputs. Enter post-hotfix kill XP before rest (the Forever 50% increase is already included), and include every minute from your current location. Unknown rest starts at zero.</p>
      <form class="guide-fields">${inputs}<label><input type="checkbox" name="restricted" ${saved.restricted ? 'checked' : ''}> All planned kills are trivial to a party member over 12 levels above them</label></form>
      <p>For a mixed pack, enter only eligible kills. Keep five minutes for logout.</p></details>
      <output aria-live="polite"></output>`;
    const form = host.querySelector('form');
    function update(save) {
      const output = host.querySelector('output');
      if (!form.checkValidity()) { output.textContent = 'Enter valid estimates for each field.'; return; }
      const v = Object.fromEntries(fields.map(([key]) => [key,form.elements[key].valueAsNumber]));
      v.restricted = form.elements.restricted.checked;
      if (save) persist(v);
      const time = v.inside + v.travel + v.recovery + v.recruit;
      const kills = v.restricted ? 0 : v.kills;
      const bonus = Math.min(v.rest, kills);
      const repeat = kills + bonus + v.earned;
      const first = repeat + v.quests;
      const hours = (rate, fraction) => {
        if (!rate) return 'unknown';
        const restBonus = Math.min(v.rest, bandXP * fraction / (1 + fraction));
        return ((bandXP-restBonus)/rate).toFixed(1)+' h';
      };
      // Apply a finite rested pool to each prospective solo alternative independently.
      const soloMinutes = xp => {
        const solo = (rate, fraction) => rate ? 60 * (xp - Math.min(v.rest, xp*fraction/(1+fraction))) / rate : Infinity;
        return Math.min(solo(v.soloRate, 1), solo(v.questRate, v.killShare/100));
      };
      const clock = v.clock - 5 - time;
      const allowance = xp => Math.min(clock, soloMinutes(xp)-time);
      const verdict = (xp, isRepeat) => {
        if (v.resets >= 5) return 'wait for an instance entry';
        if (!v.soloRate && !v.questRate) return 'enter a local solo pace';
        const wait = allowance(xp);
        if (wait < 0 || (isRepeat && wait === 0)) return 'stay solo';
        return 'up to '+wait.toFixed(1)+' idle min';
      };
      const latest = new Date(Date.UTC(2000,0,1,6,0) - (time-v.recruit+5)*60000).toISOString().slice(11,16);
      output.textContent = `To level ${band.end}: questing ${hours(v.questRate,v.killShare/100)}, grinding ${hours(v.soloRate,1)}. First clear: ${time} min, ${Math.round(first)} XP, ${verdict(first,false)}. Repeat: ${time} min, ${Math.round(repeat)} XP, ${verdict(repeat,true)}. First-clear economic idle limit: ${Math.max(0,soloMinutes(first)-time).toFixed(1)} min. Logout idle limit: ${Math.max(0,clock).toFixed(1)} min. For a 06:00 logout, depart by ${latest}. To 60 at your mixed pace: ${(remaining/pace).toFixed(1)} h.`;
    }
    form.oninput = () => update(true);
    form.onsubmit = event => event.preventDefault();
    update(false);
  }
  window.GuideForecast = {render};
})();
