export interface Toast {
	id: number;
	message: string;
	action?: { label: string; href: string };
}

class Toasts {
	items = $state<Toast[]>([]);
	#seq = 0;

	show(message: string, action?: Toast['action'], ms = 2800) {
		const id = ++this.#seq;
		this.items = [...this.items.slice(-2), { id, message, action }];
		setTimeout(() => this.dismiss(id), ms);
	}

	dismiss(id: number) {
		this.items = this.items.filter((t) => t.id !== id);
	}
}

export const toast = new Toasts();
