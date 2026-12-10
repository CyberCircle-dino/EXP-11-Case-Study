import { ChevronDown, Feather, Plus, X } from "lucide-react";
import type { CharacterProfile, Rule } from "../types/api";
import { Card } from "./ui";

export function CharacterProfileForm({
  profile,
  onChange,
  disabled,
}: {
  profile: CharacterProfile;
  onChange: (profile: CharacterProfile) => void;
  disabled: boolean;
}) {
  function rules(
    key: "facts" | "voice_rules" | "boundaries",
    prefix: string,
    label: string,
  ) {
    const items = profile[key];
    const update = (next: Rule[]) => onChange({ ...profile, [key]: next });
    return (
      <div className="rule-group">
        <div className="label-row">
          <span>{label}</span>
          <button
            type="button"
            className="text-button"
            disabled={disabled || items.length >= 20}
            onClick={() => {
              let n = 1;
              while (items.some((rule) => rule.id === `${prefix}${n}`)) n++;
              update([...items, { id: `${prefix}${n}`, text: "" }]);
            }}
            aria-label={`Add ${label}`}
          >
            <Plus size={13} />
            Add
          </button>
        </div>
        {items.map((rule, i) => (
          <div className="rule-input" key={rule.id}>
            <span>{rule.id}</span>
            <textarea
              aria-label={`${label} ${rule.id}`}
              disabled={disabled}
              rows={2}
              maxLength={1000}
              value={rule.text}
              onChange={(e) =>
                update(
                  items.map((r, j) =>
                    j === i ? { ...r, text: e.target.value } : r,
                  ),
                )
              }
            />
            <button
              type="button"
              className="icon-button"
              aria-label={`Remove rule ${rule.id}`}
              disabled={disabled || items.length === 1}
              onClick={() => update(items.filter((_, j) => i !== j))}
            >
              <X size={13} />
            </button>
          </div>
        ))}
      </div>
    );
  }
  return (
    <Card className="profile-card">
      <div className="section-heading">
        <span className="eyebrow">CHARACTER PROFILE</span>
        <Feather size={16} />
      </div>
      <div className="character-intro">
        <div className="monogram">
          O<span>✦</span>
        </div>
        <div>
          <h2>{profile.name || "Character name"}</h2>
          <p>A gentle forest mail carrier</p>
        </div>
        <span className="small-tag">Profile</span>
      </div>
      <details>
        <summary>
          Edit character profile <ChevronDown size={15} />
        </summary>
        <div className="profile-fields">
          <label>
            Character name
            <input
              value={profile.name}
              maxLength={80}
              disabled={disabled}
              onChange={(e) => onChange({ ...profile, name: e.target.value })}
            />
          </label>
          {rules("facts", "F", "Character facts")}
          {rules("voice_rules", "V", "Voice and tone")}
          {rules("boundaries", "B", "Boundaries")}
          <label>
            Creative freedom
            <textarea
              rows={3}
              maxLength={1000}
              disabled={disabled}
              value={profile.allowed_creativity}
              onChange={(e) =>
                onChange({ ...profile, allowed_creativity: e.target.value })
              }
            />
          </label>
          <div className="field-grid">
            <label>
              Max sentences
              <input
                type="number"
                min={1}
                max={10}
                disabled={disabled}
                value={profile.max_sentences}
                onChange={(e) =>
                  onChange({
                    ...profile,
                    max_sentences: Number(e.target.value),
                  })
                }
              />
            </label>
            <label>
              Max emoji
              <input
                type="number"
                min={0}
                max={10}
                disabled={disabled}
                value={profile.max_emojis}
                onChange={(e) =>
                  onChange({ ...profile, max_emojis: Number(e.target.value) })
                }
              />
            </label>
          </div>
        </div>
      </details>
      <div className="profile-foot">
        <span className="gold-dot" />
        Profile changes are versioned with each run
      </div>
    </Card>
  );
}
