-- The native .xp skip can be disabled in RestedXP settings. A level-up still
-- ends this route while leaving other groups and their guide positions alone.
local events = CreateFrame("Frame")
events:RegisterEvent("PLAYER_LEVEL_UP")
events:RegisterEvent("PLAYER_ENTERING_WORLD")
events:SetScript("OnEvent", function(_, event, newLevel)
    local level = event == "PLAYER_LEVEL_UP" and tonumber(newLevel) or UnitLevel("player")
    if level ~= 60 then return end
    C_Timer.After(0, function()
        local guide = RXPGuides.currentGuide
        if guide and guide.group == "WAtlas Laymer 52–60" and guide.labels and guide.labels.finished then
            RXPGuides.SetStep(guide.labels.finished)
        end
    end)
end)
