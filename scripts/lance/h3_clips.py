"""兰斯 50 段动作的 H3 提示词表与关键帧定义。

每段都以 `stand` / `home` / `sleep` / `drag` 四张关键帧里的两张做首尾（首尾相同即循环），
所以 50 段动画的首帧完全一致——这既是画风统一的来源，也是插件里动作之间无缝切换的前提。

`h3_batch.py` 读这张表出片；改动作只改这里。
"""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Clip:
    """一段动作：名字、帧数（17k+5）、首/尾关键帧、动作描述。"""

    name: str
    frames: int
    first: str
    last: str
    action: str


# 全片共用的画风与角色描述：首帧已经锁死长相，这里只负责提醒模型「别改画风、别改设计」。
STYLE = (
    "2D illustration animation that matches the reference image exactly: same soft pastel anime "
    "style, same character design, same line weight, same colors. Lance is a cute quadruped "
    "pegasus pony, slender and slightly feminine young male; pale white body with a faint blue "
    "tint; big fluffy sky-blue mane and a long wavy sky-blue tail; big sky-blue eyes; a pair of "
    "small folded feathered wings on his back (exactly two wings); a white lab coat with wide folded "
    "cuffs, a belted waist and two buttons; a small pale-cream blank scroll cutie mark on his flank, "
    "never yellow. He stands on four hooves and has hooves and wings only, never human hands or arms. "
    "Static locked camera, full body centered with a safe margin on every side, perfectly flat "
    "chroma-key green (#00FF00) background, no shadow on the background, no floor, no text, no "
    "watermark, no extra characters. Smooth 24fps animation, consistent design in every frame."
)

TAIL_STAND = "Begin exactly in the reference standing pose and finish in that same neutral standing pose."

TAIL_LOOP = "Start and end in the reference pose so the clip loops seamlessly."

TAIL_SLEEP_END = (
    "Begin in the reference standing pose and fall asleep standing: eyelids droop, head lowers, wings "
    "relax and droop, body settles. End asleep, eyes fully closed, head low."
)

TAIL_SLEEP_LOOP = (
    "He is asleep standing: eyes closed, head low, wings relaxed, tail hanging. Only gentle breathing; "
    "the first and last frame are the same sleeping pose."
)

TAIL_SLEEP_START = (
    "Begin asleep standing (eyes closed, head low, wings relaxed). He wakes, lifts his head, opens his "
    "eyes, stretches, and finishes in the reference standing pose."
)

TAIL_DRAG_LOOP = (
    "He is held in mid-air by an invisible force: legs dangling, wings half open, tail hanging, body "
    "swaying gently. The first and last frame are the same suspended pose."
)


CLIPS: list[Clip] = [
    # ===== 待机 =====
    Clip("待机呼吸休闲", 107, "stand", "stand",
         "He stands still in a shy, neutral idle. He breathes gently, blinks slowly once or twice, "
         "ears twitch a little, mane and tail sway very slightly. No walking, no turning."),
    Clip("待机垂眸", 107, "stand", "stand",
         "He lowers his head and eyes as if lost in thought, mane sliding over his shoulder; after a "
         "few seconds he slowly lifts his head and looks forward again."),
    Clip("待机浮空", 90, "stand", "stand",
         "He spreads his small wings, lifts a little off the ground and hovers, hooves dangling, body "
         "bobbing gently; then he settles back onto the ground and folds his wings."),
    Clip("待机·偷溜泡温泉", 107, "stand", "stand",
         "A soft white towel drapes around his neck and warm steam curls up from a small wooden bucket "
         "on the ground beside him. He glances left and right to make sure no one is watching, tiptoes "
         "a few small steps in place with a happy little shiver, hugs the towel with one wing, then "
         "settles with a content sigh as the steam drifts around him. His mouth stays closed."),
    Clip("待机·吃巧克力蛋糕", 107, "stand", "stand",
         "A small checked picnic cloth appears on the ground in front of his front hooves, with a "
         "slice of chocolate cake on a tiny plate. He lowers his head all the way down to the plate, "
         "takes a small careful bite, chews with his mouth mostly closed, ears wiggling happily, a few "
         "crumbs on the plate; he licks a little frosting from his muzzle and settles back with a shy, "
         "content look. The plate stays on the ground, not floating. His hooves stay on the ground."),
    Clip("待机·喝热可可", 107, "stand", "stand",
         "A small mug of hot cocoa with a straw sits on a low wooden stool on the ground in front of "
         "him, steam rising. He lowers his head all the way down to the mug, brings his muzzle close to "
         "the straw, takes a small sip, then lifts his head with a soft satisfied breath. His mouth "
         "stays closed around the straw, and the mug stays on the stool."),
    Clip("待机·看雪", 107, "stand", "stand",
         "Soft snowflakes begin to fall around him. He looks up with quiet delight, catches a flake on "
         "his nose and sneezes very softly, then smiles and watches the snow drift down; wings tucked, "
         "hooves still, mouth closed except for the tiny sneeze."),
    # ===== 转向 / 拖拽 =====
    Clip("转身回眸", 73, "stand", "stand",
         "He turns his body to the side in place, glances back over his shoulder toward the camera, "
         "holds for a moment, then turns back to the front. No walking, stays on the spot."),
    Clip("被拎起悬空", 90, "drag", "drag", TAIL_DRAG_LOOP),
    # ===== 点击回应 =====
    Clip("点击回应·害羞脸红", 73, "stand", "stand",
         "A shy reaction: he flinches slightly, cheeks turn pink, he lowers his head and hides part of "
         "his face behind one wing, then slowly peeks out and settles back."),
    Clip("点击回应·受惊抖翅", 73, "stand", "stand",
         "He is startled: a small jump and a quick shiver, but his wings stay folded and pressed tight "
         "against his back the whole time; ears flatten, a little sweat drop appears, then he calms "
         "down. He has exactly two folded wings, never three and never an open fan of feathers."),
    Clip("点击回应·小声应答", 73, "stand", "stand",
         "He looks up toward the camera, ears turning forward, and nods once gently, as if answering "
         "quietly, then returns to the neutral pose."),
    Clip("点击回应·开心拍拍", 73, "stand", "stand",
         "A small happy hop in place, wings flapping twice, a tiny pink heart floats above his head; he "
         "lands and stands a little shyly."),
    # ===== 移动 =====
    Clip("轻飘飘滑行", 73, "stand", "stand",
         "He spreads his wings and glides low above the ground on the spot, hooves lightly off the "
         "floor, mane and tail streaming back; then he settles down again."),
    Clip("急急小跑", 73, "stand", "stand",
         "He trots in place with quick small steps, wings half spread for balance, tail swaying, a "
         "focused expression; he stays on the same spot."),
    # ===== 小动作 =====
    Clip("打哈欠", 107, "stand", "stand",
         "He yawns widely: mouth opens, eyes squeeze shut, neck stretches forward, wings stretch; then "
         "he relaxes and blinks sleepily."),
    Clip("伸懒腰", 90, "stand", "stand",
         "He stretches with all four hooves staying on the ground: his back arches, his wings spread "
         "wide and his tail lifts; then he settles back into the neutral pose."),
    Clip("整理白大褂", 90, "stand", "stand",
         "He looks down at his white lab coat and checks the collar and belt, nodding slightly; the "
         "coat hem settles neatly, then he looks up again. His legs stay planted."),
    Clip("抖抖翅膀", 73, "stand", "stand",
         "He spreads both wings and shakes them quickly twice, feathers fluffing up, then folds them "
         "back neatly."),
    Clip("偷偷看你", 90, "stand", "stand",
         "He leans in from the side and peeks toward the camera shyly, ears forward, then pulls back "
         "and stands straight."),
    Clip("被吓一跳", 73, "stand", "stand",
         "He is startled: his body jumps up a little, wings flare open, ears flatten, a sweat drop "
         "appears; he lands and calms down."),
    Clip("打瞌睡", 107, "stand", "stand",
         "He dozes off standing: head droops bit by bit, eyes half close, small 'z' letters float up "
         "above his head; then he suddenly wakes, straightens up and blinks."),
    Clip("甩甩尾巴", 73, "stand", "stand",
         "He swishes his long tail left and right, body swaying slightly, then the tail settles."),
    # ===== 玩耍 =====
    Clip("追蝴蝶", 107, "stand", "stand",
         "A small pink butterfly flutters above his head. He looks up and follows it with his eyes, "
         "ears turning, wings fluttering gently, body swaying a little; no reaching with hooves. The "
         "butterfly flies away and he settles."),
    Clip("吹蒲公英", 107, "stand", "stand",
         "A small dandelion head appears in front of him. He leans down and blows gently; white seeds "
         "drift away through the air. He watches them go."),
    Clip("数星星", 107, "stand", "stand",
         "Small golden stars light up in the air above him one by one. He looks up and nods softly as "
         "if counting them, then smiles shyly as they fade."),
    Clip("用翅膀比心", 90, "stand", "stand",
         "He folds both wings in front of his chest so the feathers form a heart shape, blushes "
         "lightly, holds it for a moment, then opens his wings again."),
    Clip("原地转圈", 73, "stand", "stand",
         "He turns in a small circle in place, mane and tail swinging, then stops and stands, a little "
         "dizzy."),
    # ===== 小心思 =====
    Clip("害羞绞蹄", 90, "stand", "stand",
         "He lowers his head, cheeks flushed, and shifts his weight shyly from one front hoof to the "
         "other, wings tucked; then he peeks up at the camera and looks down again."),
    Clip("想爸爸了", 107, "stand", "stand",
         "He gazes off to one side with soft eyes, ears drooping a little, sighs gently, then looks "
         "back toward the camera."),
    Clip("缩成一团", 90, "stand", "stand",
         "He tucks his wings tight and crouches down, trying to make himself small, hiding his face a "
         "little, then slowly unfolds and stands up."),
    Clip("轻轻叹气", 90, "stand", "stand",
         "His back sinks a little, he exhales a long breath and his wings droop; then he shakes his "
         "wings lightly and straightens up."),
    # ===== 余额 =====
    Clip("余额·宽裕", 73, "stand", "stand",
         "He looks pleased: a small hop in place, wings flapping, a few gold coins float up around him "
         "and gently fall, then he stands happily."),
    Clip("余额·安稳", 73, "stand", "stand",
         "He stands calmly and breathes, a few soft gold coins float up around him, turn slowly and "
         "settle back down; he looks reassured."),
    Clip("余额·平常", 73, "stand", "stand",
         "He glances down at a few coins floating near his hooves, nods slightly with a neutral "
         "expression, then looks up again."),
    Clip("余额·皱眉", 73, "stand", "stand",
         "He frowns at a small pile of dull coins, ears going back, wings tightening; he looks a "
         "little worried and sighs."),
    Clip("余额·紧张", 73, "stand", "stand",
         "He crouches slightly, wings held tight, a sweat drop on his forehead; he glances left and "
         "right anxiously, tail flicking."),
    Clip("余额·告罄", 73, "stand", "stand",
         "The coins around him turn grey and crumble into dust. He lowers his body, ears down, a sweat "
         "drop sliding down, and peeks up timidly."),
    # ===== 碎碎念 =====
    Clip("碎碎念·低头嘟囔", 90, "stand", "stand",
         "He lowers his head and mutters quietly to himself with tiny nods, mane swaying; he glances "
         "up once, then looks down again."),
    Clip("碎碎念·偷偷抬眼", 90, "stand", "stand",
         "Begin in the reference pose. He lowers his head toward his chest and turns his muzzle a "
         "little toward the camera; his eyes peek up shyly from under his mane. He raises the tip of "
         "one wing to cover his mouth and muzzle completely, hiding his closed mouth, then holds this "
         "shy pose for a moment and lowers the wing, lifting his head back to the reference pose. He "
         "has exactly two wings. No open mouth, no teeth, no tongue; the mouth stays hidden."),
    Clip("碎碎念·甩尾", 90, "stand", "stand",
         "His face stays completely still in a gentle closed smile for the whole clip: the corners of "
         "his mouth stay lifted, lips closed, no talking, no mouth movement, no teeth, no tongue. Only "
         "his long tail swishes lazily left and right; his ears twitch once and his head stays still. "
         "The smile does not change."),
    # ===== 工作状态 =====
    Clip("工作状态·思考", 90, "stand", "stand",
         "He looks up thoughtfully and tilts his head; three small round dots appear above his head "
         "and light up one after another, then fade."),
    Clip("工作状态·忙碌", 73, "stand", "stand",
         "He trots in place quickly, wings half open, mane and tail bouncing, a focused and busy "
         "expression."),
    Clip("工作状态·整理", 90, "stand", "stand",
         "He looks down at his work and nods once in a while; the papers around him settle into a neat "
         "pile by themselves, then he looks up with a small satisfied nod."),
    Clip("工作状态·等待", 90, "stand", "stand",
         "He leans forward and looks toward the camera expectantly, wings tucked, waiting patiently; "
         "he shifts his weight and lets out a small breath."),
    Clip("工作状态·完成", 90, "stand", "stand",
         "He looks up happily and does a small hop, wings flapping, a pink heart and a few sparkles "
         "appear above him; he lands and stands shyly proud."),
    Clip("工作状态·出错", 73, "stand", "stand",
         "His body sinks, wings droop, ears go back, a sweat drop appears; he peeks up apologetically "
         "and lets out a small sigh."),
    # ===== 睡觉 =====
    Clip("睡觉·入睡", 107, "stand", "sleep", TAIL_SLEEP_END),
    Clip("睡觉·呼吸", 90, "sleep", "sleep", TAIL_SLEEP_LOOP),
    Clip("睡觉·醒来", 90, "sleep", "stand",
         "He wakes: his eyes open, he lifts his head, spreads his wings in a small stretch while "
         "staying on all four hooves, then stands in the neutral pose."),
]

# 返修段用的固定随机种子：同一段重出时换种子，避免复现同一个崩形/多翼/黄块。
# 新段默认仍用名字的 crc32，稳定可复现；只有需要逃离坏样本的段才在这里点掉。
SEED_OVERRIDE: dict[str, int] = {
    "碎碎念·偷偷抬眼": 2026120133,
    "碎碎念·甩尾": 2026120151,
    "点击回应·受惊抖翅": 2026120105,
    "待机·喝热可可": 2026120112,
}

# 关键帧：由上一张关键帧二次生成，保持同一套画风与设计。
KEYFRAME_PROMPTS: dict[str, str] = {
    "sleep": (
        "The pony grows sleepy while standing: eyelids droop, head slowly lowers, wings relax and droop, "
        "body settles; he falls asleep on his hooves with eyes fully closed and stays asleep, breathing "
        "slowly. " + STYLE
    ),
    "drag": (
        "An invisible force lifts the pony gently off the ground; his legs dangle, wings half open, tail "
        "hangs, and he sways slowly in mid-air, staying suspended and calm. " + STYLE
    ),
}


def prompt_of(clip: Clip) -> str:
    """拼最终提示词：动作 + 首尾约束 + 画风。"""
    tail = {
        ("stand", "stand"): TAIL_STAND,
        ("home", "home"): "",
        ("drag", "drag"): "",
        ("stand", "home"): "",
        ("home", "stand"): "",
        ("stand", "sleep"): "",
        ("sleep", "sleep"): "",
        ("sleep", "stand"): "",
    }[(clip.first, clip.last)]
    parts = [clip.action]
    if tail:
        parts.append(tail)
    parts.append(STYLE)
    return "\n\n".join(parts)
