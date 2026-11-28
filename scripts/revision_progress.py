"""Render a subject's tracker from the revision readers created by the build."""
from html import escape

LEVELS = ('Not started', 'Low confidence', 'High confidence', 'Expert')


class RevisionProgress:
    def __init__(self, root, link):
        self.root = root
        self.link = link
        self.entries = {}

    def tracker(self, subject):
        return self.root / subject / 'revision-tracker.html'

    def control(self, key, title, *, reader=False):
        label = '<span class="revision-rating-heading">Revision confidence</span>' if reader else ''
        levels = escape('|'.join(LEVELS))
        markers = ''.join(
            f'<button type="button" data-level="{i}" aria-pressed="{str(i == 0).lower()}" disabled>{level}</button>'
            for i, level in enumerate(LEVELS)
        )
        title = escape(title)
        return (f'<div class="revision-rating" role="group" aria-label="Revision confidence for {title}" data-level="0">'
                f'{label}<input type="range" min="0" max="{len(LEVELS)-1}" step="1" value="0" '
                f'data-revision-key="{escape(key)}" data-level-labels="{levels}" '
                f'aria-label="Revision confidence for {title}" aria-valuetext="{LEVELS[0]}" disabled>'
                f'<div class="revision-rating-markers">{markers}</div></div>')

    def register(self, subject, topicpage, page, key, title, *, group='', anchor=''):
        entries = self.entries.setdefault(topicpage, [])
        if any(item[0] == key for item in entries):
            raise ValueError(f'Duplicate revision key: {key}')
        entries.append((key, title, page, group, anchor))
        tracker = self.link(page, self.tracker(subject))
        anchor_attr = f' id="{escape(anchor)}"' if anchor else ''
        return (f'<div class="revision-rating-panel"{anchor_attr}>'
                f'{self.control(key, title, reader=True)}'
                f'<a href="{tracker}">Revision tracker</a></div>')

    def summary(self):
        return ('<div class="revision-summary" data-revision-summary aria-live="polite">'
                '<p><strong data-revision-coverage>0% complete</strong>'
                ' · <span data-revision-confidence>0% high confidence or expert</span></p>'
                '<div class="revision-meter" aria-hidden="true"></div>'
                '<ul class="revision-breakdown">'
                + ''.join(f'<li data-level="{i}"><span data-revision-count="{i}">0</span> {label}</li>'
                          for i, label in enumerate(LEVELS))
                + '</ul></div>')

    def topic_progress(self, page, title):
        entries = self.entries.get(page, [])
        if not entries:
            return ''
        keys = escape(' '.join(item[0] for item in entries))
        return (f'<section class="revision-topic-summary" data-revision-scope="{keys}" '
                f'aria-label="Revision progress for {escape(title)}">{self.summary()}</section>')

    def render(self, subject, topics):
        page = self.tracker(subject)
        name = subject.split(' - ')[0]
        sections = []
        for title, topicpage in topics:
            rows = []
            last_group = None
            for key, label, target, group, anchor in self.entries[topicpage]:
                if group != last_group and group and group != label:
                    rows.append(f'<h3>{escape(group)}</h3>')
                last_group = group
                href = self.link(page, target) + ('#' + anchor if anchor else '')
                rows.append(f'<div class="revision-tracker-row"><a href="{href}">{escape(label)}</a>{self.control(key, label)}</div>')
            sections.append(f'<details class="revision-tracker-topic" data-revision-scope>'
                            f'<summary>{escape(title)} <span data-revision-topic-label></span></summary>'
                            f'{self.summary()}<div class="revision-tracker-rows">{"".join(rows)}</div></details>')
        return (f'<div class="revision-tracker" data-revision-scope><h1>{escape(name)} revision tracker</h1>'
                '<p>Completion counts subtopics you’ve rated. Confidence shows the share of all subtopics rated High confidence or Expert.</p>'
                f'{self.summary()}<div class="revision-tracker-topics">{"".join(sections)}</div></div>')
