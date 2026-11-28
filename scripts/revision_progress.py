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

    def register(self, subject, topicpage, page, key, title, *, anchor=''):
        entries = self.entries.setdefault(topicpage, [])
        if key in entries:
            raise ValueError(f'Duplicate revision key: {key}')
        entries.append(key)
        tracker = self.link(page, self.tracker(subject))
        anchor_attr = f' id="{escape(anchor)}"' if anchor else ''
        return (f'<div class="revision-rating-panel"{anchor_attr}>'
                f'{self.control(key, title, reader=True)}'
                f'<a href="{tracker}">Revision tracker</a></div>')

    def summary(self, keys):
        scope = escape(' '.join(keys))
        labels = escape('|'.join(('No data', *LEVELS[1:])))
        return (f'<div class="revision-summary" data-revision-scope="{scope}" aria-live="polite">'
                '<span class="revision-completion"><strong data-revision-coverage>0%</strong> complete</span>'
                f'<span class="revision-confidence" data-revision-confidence="{labels}" data-level="0">No data</span>'
                '</div>')

    def topic_progress(self, page, title):
        return (f'<section class="revision-topic-summary" aria-label="Revision progress for {escape(title)}">'
                f'{self.summary(self.entries[page])}</section>')

    def render(self, subject, topics):
        page = self.tracker(subject)
        name = subject.split(' - ')[0]
        rows = []
        subject_keys = []
        for title, topicpage in topics:
            keys = self.entries[topicpage]
            subject_keys.extend(keys)
            rows.append(f'<li class="revision-tracker-topic"><a href="{self.link(page, topicpage)}">{escape(title)}</a>'
                        f'{self.summary(keys)}</li>')
        return (f'<div class="revision-tracker"><h1>{escape(name)} revision tracker</h1>'
                '<p>Completion is the percentage of subtopics started. Confidence is the average rating of started subtopics, rounded to the nearest level.</p>'
                '<section class="revision-subject-summary" aria-label="Overall subject progress"><h2>Overall progress</h2>'
                f'{self.summary(subject_keys)}</section>'
                f'<ul class="revision-tracker-topics">{"".join(rows)}</ul></div>')
