export interface LegalTable {
	head: string[];
	rows: string[][];
}

export interface LegalSection {
	title: string;
	paragraphs?: string[];
	items?: string[];
	table?: LegalTable;
	/** 표·목록 아래 덧붙이는 설명 */
	note?: string;
}

export interface LegalDoc {
	title: string;
	intro: string[];
	sections: LegalSection[];
	/** 부칙 */
	addendum: string[];
}
